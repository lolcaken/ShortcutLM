"use strict";
const CACHE = "shortcutlm-calibration-v1";
const files = ["./", "./transport.js"];
self.addEventListener("install", event => event.waitUntil(
  caches.open(CACHE).then(cache => cache.addAll(files)).then(() => self.skipWaiting())
));
self.addEventListener("activate", event => event.waitUntil(self.clients.claim()));
self.addEventListener("fetch", event => {
  const url = new URL(event.request.url);
  const scope = new URL(self.registration.scope);
  if (url.origin !== scope.origin || event.request.method !== "GET") return;
  if (url.pathname === scope.pathname + "offline-check") {
    event.respondWith(caches.open(CACHE).then(async cache =>
      (await cache.match(scope.href)) && (await cache.match(new URL("./transport.js", scope))) ?
        new Response("shortcutlm-calibration-cache-v1") : new Response("", {status: 503})));
    return;
  }
  const relative = url.pathname === scope.pathname ? "./" :
    url.pathname === scope.pathname + "transport.js" ? "./transport.js" : null;
  if (!relative) return;
  event.respondWith(caches.open(CACHE).then(async cache =>
    await cache.match(new URL(relative, scope)) || await fetch(event.request)));
});
