"""Recolha semanal de casas: Google Hotels pela SerpApi, em modo de casas de férias.

Uma pesquisa por destino e por semana (o plano grátis dá 250 por mês), rodando o mês
(1 a 6 meses à frente) e o número de noites (1 a 3), sempre a entrar a uma sexta-feira.
Filtros: 4 adultos, pelo menos 2 quartos, euros. Guarda todos os resultados; a escolha
(casa inteira, nota mínima) faz-se depois em SQL.
Precisa do segredo SERPAPI_KEY. Nunca imprime a chave.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from atlas.base import RAIZ, abrir, destinos, fechar_recolha, nova_recolha  # noqa: E402

FONTE = "Google Hotels pela SerpApi (casas de férias)"
MAX = int(os.environ.get("MAX_CASAS", "40"))
SO = os.environ.get("SO_DESTINOS", "")  # ex.: "MAD,LON" para testar


def pedir(chave, **params):
    params.update(engine="google_hotels", api_key=chave)
    url = "https://serpapi.com/search.json?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return json.load(r)
    except Exception as e:  # sem o URL, que leva a chave
        return {"error": f"{type(e).__name__} {getattr(e, 'code', '')}".strip()}


def sexta(ano, mes):
    d = dt.date(ano, mes, 8)
    while d.weekday() != 4:
        d += dt.timedelta(days=1)
    return d


def estadia(semana, i):
    hoje = dt.date.today()
    k = (semana + i) % 6 + 1
    m = hoje.month - 1 + k
    entrada = sexta(hoje.year + m // 12, m % 12 + 1)
    noites = (semana + i) % 3 + 1
    return entrada, entrada + dt.timedelta(days=noites), noites


def quartos(info):
    for s in info or []:
        m = re.search(r"(\d+)\s*(bedroom|quarto)", s, re.I)
        if m:
            return int(m.group(1))
    return None


def main():
    chave = os.environ["SERPAPI_KEY"]
    con = abrir()
    hoje = dt.date.today()
    semana = hoje.isocalendar()[1]
    lista = [d for d in destinos(con) if not SO or d["codigo"] in SO.split(",")][:MAX]
    rid = nova_recolha(con, "casas", FONTE)
    n = erros = 0
    brutos = os.path.join(RAIZ, "dados", "brutos", "casas")
    os.makedirs(brutos, exist_ok=True)
    for i, d in enumerate(lista):
        entrada, saida, nn = estadia(semana, i)
        r = pedir(chave, q=f"{d['cidade']}, {d['pais']}", check_in_date=entrada.isoformat(),
                  check_out_date=saida.isoformat(), adults=4, currency="EUR", gl="pt", hl="pt",
                  vacation_rentals="true", bedrooms=2, sort_by=3)
        if r.get("error"):
            erros += 1
            print(f"{d['codigo']} {entrada}: {r['error']}")
            continue
        r.pop("search_metadata", None)
        if i == 0:  # uma resposta inteira por semana, para conferir o formato
            with open(os.path.join(brutos, f"{hoje}-{d['codigo']}.json"), "w", encoding="utf-8") as f:
                json.dump(r, f, ensure_ascii=False, indent=1)
        for p in r.get("properties") or []:
            total = (p.get("total_rate") or {}).get("extracted_lowest")
            if total is None:
                noite = (p.get("rate_per_night") or {}).get("extracted_lowest")
                total = noite * nn if noite is not None else None
            if total is None:
                continue
            info = p.get("essential_info") or []
            con.execute("""INSERT INTO casas (recolha_id,destino,entrada,saida,noites,total_eur,nome,tipo,
                           quartos,nota,nota_escala,distancia,fonte,visto_em,link)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (rid, d["codigo"], entrada.isoformat(), saida.isoformat(), nn, total, p.get("name"),
                         " · ".join(info[:1]) or p.get("type"), quartos(info), p.get("overall_rating"), 5,
                         None, FONTE, hoje.isoformat(), p.get("link")))
            n += 1
        time.sleep(0.5)
    fechar_recolha(con, rid, n, erros, f"{len(lista)} pesquisas, semana {semana}")
    print(f"Casas: {n} anúncios de {len(lista)} pesquisas, {erros} com erro.")
    if n == 0:
        sys.exit("Nenhuma casa recolhida: ver os erros acima.")


if __name__ == "__main__":
    main()
