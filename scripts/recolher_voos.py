"""Recolha semanal de voos: Travelpayouts (Aviasales Data API), Lisboa para cada destino.

Preços ida e volta por pessoa, tirados da cache de pesquisas de outros utilizadores
(guardados de 2 a 7 dias). Pede os próximos MESES meses, um pedido por destino e mês.
Precisa do segredo TRAVELPAYOUTS_TOKEN. Nunca imprime o token.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from atlas.base import abrir, destinos, fechar_recolha, nova_recolha  # noqa: E402

ORIGEM = "LIS"
MESES = int(os.environ.get("MESES", "12"))  # 12 meses desde 8/12 (decisão do João); depois de 6 há poucos preços
FONTE = "Travelpayouts (Aviasales Data API, cache)"


def pedir(token, caminho, **params):
    params["token"] = token
    url = "https://api.travelpayouts.com" + caminho + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept-Encoding": "identity"})
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # sem o URL, que leva o token
            erro = f"{type(e).__name__} {getattr(e, 'code', '')}".strip()
            time.sleep(2 * (tentativa + 1))
    return {"erro": erro}


def meses(n):
    hoje = dt.date.today()
    a, m = hoje.year, hoje.month
    for _ in range(n):
        yield f"{a}-{m:02d}"
        m += 1
        if m == 13:
            a, m = a + 1, 1


def noites(ida, volta):
    try:
        return (dt.date.fromisoformat(volta[:10]) - dt.date.fromisoformat(ida[:10])).days
    except (TypeError, ValueError):
        return None


def main():
    token = os.environ["TRAVELPAYOUTS_TOKEN"]
    con = abrir()
    hoje = dt.date.today().isoformat()
    rid = nova_recolha(con, "voos", FONTE)
    n = erros = 0
    for d in destinos(con):
        for mes in meses(MESES):
            r = pedir(token, "/aviasales/v3/prices_for_dates", origin=ORIGEM, destination=d["iata_cidade"],
                      departure_at=mes, one_way="false", currency="eur", sorting="price",
                      direct="false", unique="false", limit=1000)
            if "erro" in r or not r.get("success", True):
                erros += 1
                print(f"{d['codigo']} {mes}: {r.get('erro') or r.get('error')}")
                continue
            for x in r.get("data") or []:
                nn = noites(x.get("departure_at"), x.get("return_at"))
                if nn is None or not 1 <= nn <= 14:
                    continue
                link = "https://www.aviasales.com" + x["link"] if x.get("link") else None
                con.execute("""INSERT INTO voos (recolha_id,destino,aeroporto,ida,volta,noites,preco_eur,companhia,
                               escalas,fonte,visto_em,link) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (rid, d["codigo"], x.get("destination_airport"), x.get("departure_at"),
                             x.get("return_at"), nn, x.get("price"), x.get("airline"),
                             max(x.get("transfers") or 0, x.get("return_transfers") or 0),
                             FONTE, hoje, link))
                n += 1
            time.sleep(0.3)
    fechar_recolha(con, rid, n, erros, f"{MESES} meses a partir de {hoje}")
    print(f"Voos: {n} preços, {erros} pedidos com erro.")
    if n == 0:
        sys.exit("Nenhum voo recolhido: ver os erros acima.")


if __name__ == "__main__":
    main()
