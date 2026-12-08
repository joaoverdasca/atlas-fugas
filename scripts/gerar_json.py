"""Gera docs/atlas.json a partir da base: o custo real habitual por pessoa.

Por destino, mês de partida e número de noites:
  total = voo (ida e volta) + casa por noite × noites ÷ 4 + transportes + comida × (noites + 0,5) + ETA
Mediana, P25 e P75 calculam-se aqui em Python por agora; o exercício de SQL
(consultas/exercicios.sql) é passá-los para a base.
"""
import datetime as dt
import json
import os
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from atlas.base import RAIZ, abrir  # noqa: E402

JANELA_DIAS = int(os.environ.get("JANELA_DIAS", "56"))  # só preços vistos nas últimas 8 semanas
NOITES = tuple(range(1, 15))  # 1 a 14 noites desde 8/12


def quantis(v):
    v = sorted(v)
    if not v:
        return None
    if len(v) == 1:
        return {"med": v[0], "p25": v[0], "p75": v[0], "min": v[0], "n": 1}
    q = st.quantiles(v, n=4, method="inclusive")
    return {"med": round(q[1], 2), "p25": round(q[0], 2), "p75": round(q[2], 2), "min": v[0], "n": len(v)}


def tipo(q):
    """Casa de 1 quarto (ou estúdio), 2 quartos, ou 3 e mais."""
    if q is None:
        return None
    return "1" if q <= 1 else "2" if q == 2 else "3"


def dias_baratos(vs, k=3):
    melhor = {}
    for v in vs:
        ida = (v["ida"] or "")[:10]
        if ida and ida > dt.date.today().isoformat() and (ida not in melhor or v["preco_eur"] < melhor[ida][2]):
            melhor[ida] = (ida, (v["volta"] or "")[:10], v["preco_eur"])
    return [{"ida": a, "volta": b, "voo": round(p)} for a, b, p in sorted(melhor.values(), key=lambda x: (x[2], x[0]))[:k]]


def main():
    con = abrir()
    desde = (dt.date.today() - dt.timedelta(days=JANELA_DIAS)).isoformat()
    hoje_mes = dt.date.today().strftime("%Y-%m")
    out = {"gerado": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           "janela_dias": JANELA_DIAS, "formula": "voo + casa ÷ 4 + transportes + comida × (noites + 0,5) + ETA",
           "recolhas": [dict(r) for r in con.execute(
               "SELECT tipo, MAX(quando) AS ultima, SUM(registos) AS registos FROM recolhas GROUP BY tipo")],
           "destinos": [], "proporcao_quartos": {}}
    pendentes = []
    for d in con.execute("SELECT * FROM destinos ORDER BY cidade"):
        voos = con.execute("""SELECT mes, noites, ida, volta, preco_eur, companhia, semana FROM voos_mes
                              WHERE destino=? AND semana>=strftime('%Y-%W', ?) AND mes>=?""", (d["codigo"], desde, hoje_mes)).fetchall()
        casas = con.execute("""SELECT mes, noite_eur, quartos FROM casas_noite WHERE destino=? AND visto_em>=?
                               AND ((nota_escala=5 AND nota>=4.3) OR (nota_escala=10 AND nota>=8.0) OR nota IS NULL)""",
                            (d["codigo"], desde)).fetchall()
        # casa: mediana por noite das 5 mais baratas de cada pesquisa seria o ideal; por agora, P25 de todas
        # o total habitual (4 pessoas) usa as casas de 2 quartos; as de quartos desconhecidos também
        # (vinham das pesquisas de "2 quartos ou mais"), as de 1 e de 3+ quartos não
        casas4 = [c for c in casas if tipo(c["quartos"]) in ("2", None)]
        casa_todas = sorted(c["noite_eur"] for c in casas4)
        meses = {}
        for mes in sorted({v["mes"] for v in voos}):
            por_n = {}
            for n in NOITES:
                pv = [v["preco_eur"] for v in voos if v["mes"] == mes and v["noites"] == n]
                if not pv:
                    continue
                qv = quantis(pv)
                cm = sorted(c["noite_eur"] for c in casas4 if c["mes"] == mes)
                proprio = len(cm) >= 3
                qc = quantis(cm if proprio else casa_todas)
                fixo = (d["transporte_eur"] or 0) + (d["comida_dia_eur"] or 0) * (n + 0.5) + (d["eta_eur"] or 0)
                def tot(k):
                    return round(qv[k] + (qc[k] * n / 4 if qc else 0) + fixo)
                fr = sum(1 for v in voos if v["mes"] == mes and v["noites"] == n and (v["companhia"] or "").startswith("FR"))
                por_n[str(n)] = {
                    "total": {k: tot(k) for k in ("med", "p25", "p75")} if qc else None,
                    "voo": qv, "ryanair": round(fr / len(pv), 2),
                    "casa_noite": {**qc, "do_mes": proprio} if qc else None,
                    "fixo": round(fixo, 2),
                    # os 3 dias de partida mais baratos que se viram, cada um com o voo mais barato desse dia
                    "dias": dias_baratos([v for v in voos if v["mes"] == mes and v["noites"] == n]),
                }
            if por_n:
                meses[mes] = por_n
        # casas por tipo (1, 2 e 3+ quartos) e por mês; o mês usa as suas casas se tiver 3 ou mais
        casas_mes = {}
        for mes in meses:
            por_tipo = {}
            for t in ("1", "2", "3"):
                tc = [c for c in casas if tipo(c["quartos"]) == t]
                cm = [c["noite_eur"] for c in tc if c["mes"] == mes]
                proprio = len(cm) >= 3
                q = quantis(cm if proprio else [c["noite_eur"] for c in tc])
                por_tipo[t] = {**q, "do_mes": proprio, "est": False} if q else None
            casas_mes[mes] = por_tipo
        pendentes.append(casas_mes)
        out["destinos"].append({
            "codigo": d["codigo"], "cidade": d["cidade"], "pais": d["pais"], "lat": d["lat"], "lon": d["lon"],
            "passaporte": bool(d["passaporte"]),
            "cabaz": {"transporte": d["transporte_eur"], "comida_dia": d["comida_dia_eur"], "eta": d["eta_eur"],
                      "fonte": d["fonte_cabaz"], "data": d["data_cabaz"]},
            "meses": meses,
            "casas": casas_mes,
        })
    # tipos sem casas vistas num destino: estimativa a partir dos 2 quartos, com a proporção medida nas
    # cidades que têm os dois tipos (mediana das proporções); sem proporção medida fica sem preço
    for t in ("1", "3"):
        rs = []
        for cm in pendentes:
            for x in cm.values():
                if x.get(t) and x.get("2") and not x[t]["est"]:
                    rs.append(x[t]["med"] / x["2"]["med"])
        r = st.median(rs) if len(rs) >= 3 else None
        out["proporcao_quartos"][t] = round(r, 3) if r else None
        for cm in pendentes:
            for x in cm.values():
                if not x.get(t) and x.get("2") and r:
                    x[t] = {k: (round(v * r, 2) if k in ("med", "p25", "p75", "min") else v) for k, v in x["2"].items()}
                    x[t]["est"] = True
    os.makedirs(os.path.join(RAIZ, "docs"), exist_ok=True)
    with open(os.path.join(RAIZ, "docs", "atlas.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    com = sum(1 for x in out["destinos"] if x["meses"])
    print(f"atlas.json: {com} de {len(out['destinos'])} destinos com preços.")


if __name__ == "__main__":
    main()
