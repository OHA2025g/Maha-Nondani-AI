/* Minimal PWA service worker — cache shell for offline Office/Work */
const CACHE = "maha-nondani-v1";
const PRECACHE = ["/", "/index.html", "/manifest.json", "/work", "/office"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(PRECACHE).catch(() => undefined)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET") return;
  if (url.pathname.startsWith("/api/")) {
    event.respondWith(
      fetch(event.request)
        .then((r) => {
          const clone = r.clone();
          caches.open(CACHE).then((c) => c.put(event.request, clone)).catch(() => undefined);
          return r;
        })
        .catch(() => caches.match(event.request))
    );
    return;
  }
  event.respondWith(
    caches.match(event.request).then((hit) => hit || fetch(event.request).then((r) => {
      const clone = r.clone();
      caches.open(CACHE).then((c) => c.put(event.request, clone)).catch(() => undefined);
      return r;
    }).catch(() => caches.match("/")))
  );
});
