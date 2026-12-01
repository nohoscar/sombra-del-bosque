// Service worker: deja el juego instalable y abre rapido.
// Estrategia: lo ya visto sale al instante y se actualiza por detras (la siguiente vez ya es la version nueva).
// Los videos no se guardan aqui (son pesados y piden rangos): van directo a la red.
const CACHE = "sombra-v1";

self.addEventListener("install", (e) => { self.skipWaiting(); });
self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    for (const k of await caches.keys()) if (k !== CACHE) await caches.delete(k);
    await self.clients.claim();
  })());
});

self.addEventListener("fetch", (e) => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.startsWith("/video/") || req.headers.has("range")) return;
  e.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const hit = await cache.match(req);
    const net = fetch(req).then((res) => { if (res && res.ok) cache.put(req, res.clone()); return res; }).catch(() => null);
    return hit || (await net) || new Response("Sin conexion", { status: 503 });
  })());
});
