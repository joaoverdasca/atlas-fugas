"""Mostra quantas pesquisas da SerpApi já se gastaram e quantas sobram (a consulta da conta não conta).
Nunca imprime a chave."""
import json
import os
import urllib.request

try:
    with urllib.request.urlopen("https://serpapi.com/account.json?api_key=" + os.environ["SERPAPI_KEY"], timeout=30) as r:
        a = json.load(r)
    print("SerpApi:", {k: a.get(k) for k in ("plan_name", "searches_per_month", "this_month_usage",
                                              "plan_searches_left", "total_searches_left")})
except Exception as e:  # sem o URL, que leva a chave
    print("SerpApi: não foi possível ler a conta,", type(e).__name__)
