"""Cria a base e carrega os destinos e os preços vistos à mão a 6/12/2026.

Corre-se uma vez (ou de novo para refazer a base do zero com --refazer).
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from atlas.base import BASE, RAIZ, abrir, fechar_recolha, nova_recolha  # noqa: E402

VISTO = "2026-12-06"
NOMES = {"Ryanair": "FR", "easyJet": "U2", "Iberia": "IB", "TAP": "TP", "Vueling": "VY",
         "Transavia": "HV", "Wizz Air": "W6", "Air Europa": "UX", "Volotea": "V7",
         "Binter": "NT", "SATA": "S4", "Azores Airlines": "S4", "Lufthansa": "LH"}
# ids da página que não são o código da cidade
CIDADE = {"BGY": "MIL", "STN": "LON", "BVA": "PAR", "FCO": "ROM", "CRL": "BRU", "POR": "OPO"}


def cod(i):
    return CIDADE.get(i, i)


def comp(nome):
    if not nome:
        return None
    return NOMES.get(nome, nome)


def num(s):
    try:
        return float(str(s).replace(",", "."))
    except (TypeError, ValueError):
        return None


def main():
    if "--refazer" in sys.argv and os.path.exists(BASE):
        os.remove(BASE)
    con = abrir()
    with open(os.path.join(RAIZ, "dados", "destinos.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            con.execute("""INSERT OR REPLACE INTO destinos VALUES
                (:codigo,:cidade,:pais,:iata_cidade,:lat,:lon,:transporte_eur,:comida_dia_eur,
                 :eta_eur,:passaporte,:fonte_cabaz,:data_cabaz)""", r)
    if con.execute("SELECT COUNT(*) FROM recolhas WHERE tipo='semente'").fetchone()[0]:
        print("A semente já estava carregada.")
        con.commit()
        return
    rid = nova_recolha(con, "semente", "à mão: Google Voos, Kayak, Skyscanner, Booking, Airbnb, Trip.com",
                       "Preços da página Fugas de dezembro, vistos a 6/12/2026")
    nv = nc = 0
    sem = os.path.join(RAIZ, "dados", "semente")

    natal = json.load(open(os.path.join(sem, "natal_2026-12-06.json"), encoding="utf-8"))
    for i, porn in natal.items():
        if i.endswith("b"):
            continue  # autocarro, fica de fora do Atlas
        for n, e in porn.items():
            n = int(n)
            ida, volta = e["o"][0], e["i"][0]
            mesma = e["o"][3] if e["o"][3] == e["i"][3] else None
            con.execute("""INSERT INTO voos (recolha_id,destino,aeroporto,ida,volta,noites,preco_eur,companhia,
                           escalas,fonte,visto_em,link) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (rid, cod(i), i, ida, volta, n, e["t"], comp(mesma) or "/".join(
                            sorted(x for x in {comp(e["o"][3]), comp(e["i"][3])} if x)),
                         None, e.get("tv") or e["o"][4] or "à mão", VISTO, e.get("fu")))
            nv += 1
            if e.get("h") and e.get("hd"):
                h = e["h"]
                nota = num(h[2])
                con.execute("""INSERT INTO casas (recolha_id,destino,entrada,saida,noites,total_eur,nome,tipo,
                               quartos,nota,nota_escala,distancia,fonte,visto_em,link)
                               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (rid, cod(i), e["hd"][0], e["hd"][1], n, h[1], h[0], None, 2, nota,
                             5 if nota is not None and nota <= 5 else 10, h[3], e.get("hs"), VISTO, e.get("hu")))
                nc += 1

    ano = json.load(open(os.path.join(sem, "ano_novo_2026-12-06.json"), encoding="utf-8"))
    for i, porn in ano.items():
        if i.endswith("b") or i == "POR":
            continue  # autocarro
        for n, e in porn.items():
            n = int(n)
            a, b = e["k"].split(">")
            ida = f"2026-12-{int(a):02d}"
            volta = f"2027-01-{int(b):02d}"
            con.execute("""INSERT INTO voos (recolha_id,destino,aeroporto,ida,volta,noites,preco_eur,companhia,
                           escalas,fonte,visto_em,link) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (rid, cod(i), i, ida, volta, n, e["p"][0], None, None, "à mão (passagem de ano)", VISTO, None))
            nv += 1
            if e.get("h"):
                h = e["h"]
                nota = num(h[2])
                con.execute("""INSERT INTO casas (recolha_id,destino,entrada,saida,noites,total_eur,nome,tipo,
                               quartos,nota,nota_escala,distancia,fonte,visto_em,link)
                               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                            (rid, cod(i), ida, volta, n, h[1], h[0], None, 2, nota,
                             5 if nota is not None and nota <= 5 else 10, h[3], e.get("hs"), VISTO, e.get("hu")))
                nc += 1
    fechar_recolha(con, rid, nv + nc, 0, f"{nv} voos e {nc} casas")
    print(f"Semente carregada: {nv} voos e {nc} casas.")


if __name__ == "__main__":
    main()
