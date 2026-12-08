/* Atlas de fugas: rede primeiro, cache como reserva (offline com os últimos dados). */
const CACHE = "atlas-8e5d2d658d";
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
