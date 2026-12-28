/* VREK iOS PWA service worker: app shell offline, network-first pages. */
const VERSION = "vrek-ios-2026-12-28-3";
const SHELL = ["/", "/app", "/index.html", "/manifest.webmanifest",
  "/assets/logo.png", "/assets/favicon.png", "/assets/apple-touch-icon.png",
  "/assets/icons/icon-192.png", "/assets/icons/icon-512.png", "/assets/supabase.js"];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys =>
    Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))
  ).then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return; // API/media: network
  if (req.mode === "navigate") {
    e.respondWith(fetch(req, {cache: "no-store"}).then(res => {
      const copy = res.clone();
      caches.open(VERSION).then(c => c.put("/index.html", copy));
      return res;
    }).catch(() => caches.match("/index.html")));
    return;
  }
  e.respondWith(caches.match(req).then(hit => {
    const net = fetch(req, {cache: "no-cache"}).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(VERSION).then(c => c.put(req, copy)); }
      return res;
    }).catch(() => hit);
    return hit || net; // stale-while-revalidate for static assets
  }));
});
