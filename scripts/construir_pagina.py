"""Constrói a página do Atlas: docs/index.html e docs/sw.js.

Lê o modelo (pagina/atlas.tpl.html) e o docs/atlas.json, e embute os dados na página,
para ela funcionar sozinha (num artefacto do claude.ai, ou offline). No GitHub Pages a página
tenta ainda buscar o ./atlas.json mais recente e usa-o se vier.
O service worker leva a versão no nome da cache, para a versão nova substituir a antiga.
"""
import base64
import hashlib
import io
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(RAIZ, "docs")

SW = r"""/* Atlas de fugas: rede primeiro, cache como reserva (offline com os últimos dados). */
const CACHE = "atlas-%(versao)s";
const BASE = ["./", "./index.html", "./atlas.json", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png", "./apple-touch-icon.png"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => Promise.all(BASE.map(u => c.add(u).catch(() => null)))).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("atlas-") && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const r = e.request;
  if (r.method !== "GET") return;
  const u = new URL(r.url);
  const meu = u.origin === self.location.origin;
  const letra = /^https:\/\/fonts\.(googleapis|gstatic)\.com$/.test(u.origin);
  if (!meu && !letra) return;
  e.respondWith(fetch(r).then(res => {
    if (res && (res.ok || res.type === "opaque")) { const cp = res.clone(); caches.open(CACHE).then(c => c.put(r, cp)); }
    return res;
  }).catch(() => caches.match(r, {ignoreSearch: meu}).then(m => m || (r.mode === "navigate" ? caches.match("./index.html") : Response.error()))));
});
"""


def main():
    tpl = io.open(os.path.join(RAIZ, "pagina", "atlas.tpl.html"), encoding="utf-8").read()
    with io.open(os.path.join(DOCS, "atlas.json"), encoding="utf-8") as f:
        dados = json.load(f)
    js = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    js = js.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    with open(os.path.join(DOCS, "apple-touch-icon.png"), "rb") as f:
        icone = "data:image/png;base64," + base64.b64encode(f.read()).decode()
    versao = hashlib.sha1((tpl + js).encode("utf-8")).hexdigest()[:10]
    for marca, n in (("/*ATLAS*/", 1), ("/*BUILD*/", 1), ("/*ICON*/", 2)):
        assert tpl.count(marca) == n, marca
    pag = tpl.replace("/*ATLAS*/", js).replace("/*BUILD*/", versao).replace("/*ICON*/", icone)
    with io.open(os.path.join(DOCS, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(pag)
    with io.open(os.path.join(DOCS, "sw.js"), "w", encoding="utf-8", newline="\n") as f:
        f.write(SW % {"versao": versao})
    com = sum(1 for d in dados.get("destinos", []) if d.get("meses"))
    print(f"docs/index.html: {len(pag) // 1024} KB, {com} destinos com preços, versão {versao}.")


if __name__ == "__main__":
    main()
