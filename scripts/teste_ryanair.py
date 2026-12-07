"""Fase 0: a Travelpayouts (Aviasales Data API) traz a Ryanair a partir de Lisboa?

Corre no GitHub Actions com o segredo TRAVELPAYOUTS_TOKEN. Não imprime o token.
"""
import json
import os
import urllib.parse
import urllib.request
from collections import Counter

TOKEN = os.environ["TRAVELPAYOUTS_TOKEN"]
ORIGEM = "LIS"
# Destinos onde a Ryanair voa a partir de Lisboa (códigos de cidade IATA).
DESTINOS = {"MIL": "Milão", "BRU": "Bruxelas", "LON": "Londres", "DUB": "Dublin", "RAK": "Marraquexe"}
MESES = ["2027-01", "2027-02", "2027-03"]


def pedir(caminho, **params):
    params["token"] = TOKEN
    url = "https://api.travelpayouts.com" + caminho + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept-Encoding": "identity"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except Exception as e:  # erro HTTP ou rede: mostra-se sem o URL (que leva o token)
        return {"erro": type(e).__name__ + ": " + str(getattr(e, "code", "")) }


resumo = {"origem": ORIGEM, "destinos": {}}
total = Counter()
for cod, nome in DESTINOS.items():
    linhas = []
    for mes in MESES:
        d = pedir("/aviasales/v3/prices_for_dates", origin=ORIGEM, destination=cod,
                  departure_at=mes, currency="eur", sorting="price", direct="false",
                  unique="false", limit=100, one_way="true")
        if "erro" in d:
            linhas.append({"mes": mes, "erro": d["erro"]})
            continue
        dados = d.get("data") or []
        cias = Counter(x.get("airline") for x in dados)
        total.update(cias)
        fr = [x for x in dados if x.get("airline") == "FR"]
        linhas.append({
            "mes": mes,
            "resultados": len(dados),
            "companhias": dict(cias.most_common()),
            "ryanair": len(fr),
            "mais_barato": min((x["price"] for x in dados), default=None),
            "mais_barato_ryanair": min((x["price"] for x in fr), default=None),
        })
    resumo["destinos"][f"{cod} {nome}"] = linhas

resumo["companhias_no_total"] = dict(total.most_common())
resumo["tem_ryanair"] = total.get("FR", 0) > 0

# Mapa de preços a partir de Lisboa (Price Map API, se responder com este token).
mapa = pedir("/v1/city-directions", origin=ORIGEM, currency="eur")
if "erro" in mapa:
    resumo["city_directions"] = mapa
else:
    dados = mapa.get("data") or {}
    cias = Counter(v.get("airline") for v in dados.values())
    resumo["city_directions"] = {"destinos": len(dados), "companhias": dict(cias.most_common(10))}

print(json.dumps(resumo, ensure_ascii=False, indent=2))
os.makedirs("saida", exist_ok=True)
with open("saida/teste_ryanair.json", "w", encoding="utf-8") as f:
    json.dump(resumo, f, ensure_ascii=False, indent=2)
