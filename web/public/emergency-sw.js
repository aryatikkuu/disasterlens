// Keep only the public emergency card. Never cache reports, location data or live warnings.
const CACHE = "disasterlens-safety-v1";
const CARD = "/emergency.html";

// A captive portal, sign-in screen or truncated page can also return HTTP 200.
// Keep the previous guide unless we received a complete replacement.
async function refreshGuide() {
  const response = await fetch(CARD, { cache: "no-store", redirect: "error" });
  if (response.status !== 200 || !response.headers.get("content-type")?.includes("text/html")) {
    throw new Error("Emergency guide unavailable");
  }
  const html = await response.clone().text();
  if (!html.includes('id="emergency-guide"') || !html.includes('href="tel:') || !html.includes("</html>")) {
    throw new Error("Incomplete emergency guide");
  }
  const cache = await caches.open(CACHE);
  await cache.put(CARD, response.clone());
  return response;
}

self.addEventListener("install", event => {
  event.waitUntil(refreshGuide().then(() => self.skipWaiting()));
});
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));

self.addEventListener("fetch", event => {
  const url = new URL(event.request.url);
  if (url.origin !== location.origin || event.request.method !== "GET" ||
      event.request.mode !== "navigate" || !["/", "/index.html", CARD].includes(url.pathname)) return;

  // Refresh on every online visit, including visits where SOS is never opened.
  const refresh = refreshGuide().catch(() => undefined);
  event.waitUntil(refresh);
  event.respondWith((async () => {
    const card = await caches.match(CARD, { cacheName: CACHE }).catch(() => undefined);
    if (url.pathname === CARD) {
      // A slow connection must not block emergency access. Finish the update in the background.
      const fresh = card ? await Promise.race([refresh, new Promise(resolve =>
        setTimeout(() => resolve(null), 1200))]) : await refresh;
      return fresh || card || fetch(event.request);
    }
    try {
      const response = await fetch(event.request);
      return response.ok || !card ? response : card;
    } catch {
      return card || Response.error();
    }
  })());
});
