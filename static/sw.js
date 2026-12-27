/* QGrab service worker — caches the app shell so the installed app
   opens instantly and the homepage works offline. API calls and media
   downloads are NEVER cached; they always go to the network. */
const CACHE = "qgrab-shell-v64-20261227";
const SHELL = [
  "/",
  "/all-tools",
  "/download-history",
  "/telegram-proxies",
  "/static/manifest.webmanifest?v=20261225d",
  "/static/icons/qgrab-icon-192-20261225.png",
  "/static/icons/qgrab-icon-512-20261225.png",
  "/static/icons/qgrab-icon-maskable-512-20261225.png",
  "/static/icons/qgrab-apple-touch-20261225.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) =>
        // Tolerant shell caching (install fix, 2026-11-07): add each shell
        // file individually, so ONE failing fetch cannot fail the whole
        // install — a failed install means the worker never activates and
        // Chrome never offers the install prompt.
        Promise.allSettled(SHELL.map((url) => cache.add(url)))
      )
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);

  // Never intercept API or download traffic.
  if (url.pathname.startsWith("/api/") || url.pathname.startsWith("/download")) {
    return;
  }

  // Page navigations: network first, fall back to the cached shell offline.
  if (event.request.mode === "navigate" && ["/all-tools","/download-history","/telegram-proxies"].includes(url.pathname)) {
    // Creator Hub fast (.110): cache se foran, peeche fresh copy.
    event.respondWith(
      caches.open(CACHE).then((cache) =>
        cache.match(url.pathname).then((cached) => {
          const fresh = fetch(event.request)
            .then((resp) => {
              if (resp && resp.status === 200) cache.put(url.pathname, resp.clone());
              return resp;
            })
            .catch(() => cached);
          return cached || fresh;
        })
      )
    );
    return;
  }

  if (event.request.mode === "navigate") {
    event.respondWith(
      fetch(event.request)
        .then((resp) => {
          // Refresh the cached shell ONLY from the homepage itself.
          // (Audit fix: this used to store EVERY navigation's
          // response under "/", so after visiting e.g. /terms the
          // offline fallback served the Terms page as the homepage.)
          if (url.pathname === "/" && resp && resp.status === 200) {
            const copy = resp.clone();
            caches.open(CACHE).then((cache) => cache.put("/", copy));
          }
          return resp;
        })
        .catch(() => caches.match("/"))
    );
    return;
  }

  // Static assets: cache first, then network (and refresh the cache).
  event.respondWith(
    caches.match(event.request).then((hit) => {
      const network = fetch(event.request).then((resp) => {
        if (resp && resp.status === 200) {
          const copy = resp.clone();
          caches.open(CACHE).then((cache) => cache.put(event.request, copy));
        }
        return resp;
      }).catch(() => hit);
      return hit || network;
    })
  );
});
