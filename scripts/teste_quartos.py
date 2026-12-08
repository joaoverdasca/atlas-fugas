"""Teste de 8/12: uma pesquisa de casas com "1 quarto ou mais" traz casas de 1 e de 2 quartos que cheguem?

Duas pesquisas no Google Hotels (SerpApi, casas de férias) para Madrid, numa sexta do próximo mês, 2 noites:
2 adultos e 4 adultos, ambas com bedrooms=1 e ordenadas pelo preço. Gasta 2 das 250 pesquisas grátis do mês.
Escreve em saida/ a contagem por número de quartos e a mediana por noite de cada tipo. Nunca imprime a chave.
"""
import datetime as dt
import json
import os
import re
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recolher_casas import pedir, sexta  # noqa: E402


def campo(info, padrao):
    for s in info or []:
        m = re.search(padrao, s, re.I)
        if m:
            return int(m.group(1))
    return None


def main():
    chave = os.environ["SERPAPI_KEY"]
    hoje = dt.date.today()
    m = hoje.month % 12 + 1
    entrada = sexta(hoje.year + (1 if m == 1 else 0), m)
    saida = entrada + dt.timedelta(days=2)
    os.makedirs("saida", exist_ok=True)
    linhas = []
    for adultos in (2, 4):
        r = pedir(chave, q="Madrid, Espanha", check_in_date=entrada.isoformat(), check_out_date=saida.isoformat(),
                  adults=adultos, currency="EUR", gl="pt", hl="pt", vacation_rentals="true", bedrooms=1, sort_by=3)
        if r.get("error"):
            linhas.append(f"{adultos} adultos: erro {r['error']}")
            continue
        r.pop("search_metadata", None)
        with open(f"saida/madrid-{adultos}-adultos.json", "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
        por = {}
        for p in r.get("properties") or []:
            info = p.get("essential_info") or []
            q = campo(info, r"(\d+)\s*(quarto|bedroom)")
            noite = (p.get("rate_per_night") or {}).get("extracted_lowest")
            if noite is not None:
                por.setdefault(q, []).append(noite)
        tot = sum(len(v) for v in por.values())
        linhas.append(f"{adultos} adultos, {entrada} a {saida}: {tot} casas com preço")
        for q in sorted(por, key=lambda x: (x is None, x)):
            v = por[q]
            linhas.append(f"  {q if q is not None else '?'} quartos: {len(v)} casas, mediana {st.median(v):.0f} EUR/noite, "
                          f"min {min(v):.0f}")
    texto = "\n".join(linhas)
    print(texto)
    with open("saida/resumo.txt", "w", encoding="utf-8") as f:
        f.write(texto + "\n")


if __name__ == "__main__":
    main()
