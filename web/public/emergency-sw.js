// Keep only the public emergency card. Never cache reports, location data or live warnings.
const CACHE = "disasterlens-safety-v1";
const CARD = "/emergency.html";
self.addEventListener("install", event => event.waitUntil((async () => {
  const cache = await caches.open(CACHE);
  await cache.add(new Request(CARD, { cache: "reload" }));
  await self.skipWaiting();
})()));
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", event => {
  const url = new URL(event.request.url);
  if (url.origin !== location.origin || event.request.mode !== "navigate" ||
      !["/", "/index.html", CARD].includes(url.pathname)) return;
  event.respondWith((async () => {
    const card = await caches.match(CARD, { cacheName: CACHE });
    if (url.pathname === CARD && card) return card;
    try {
      const response = await fetch(event.request);
      return response.ok || !card ? response : card;
    } catch {
      return card || Response.error();
    }
  })());
});
