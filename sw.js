/* VREK iOS pausado temporalmente: limpia caché, se desregistra y redirige a vorek.lat. */
self.addEventListener("install", function(e){ e.waitUntil(self.skipWaiting()); });
self.addEventListener("activate", function(e){
  e.waitUntil((async function(){
    try{
      var keys = await caches.keys();
      await Promise.all(keys.map(function(k){ return caches.delete(k); }));
    }catch(_){}
    try{ await self.clients.claim(); }catch(_){}
    try{ await self.registration.unregister(); }catch(_){}
  })());
});
self.addEventListener("fetch", function(e){
  if(e.request.mode === "navigate"){
    var url = new URL(e.request.url);
    var safe = /^\/(app|descargas)(\/|$)/.test(url.pathname);
    var dest = "https://vorek.lat" + (safe ? url.pathname + url.search + url.hash : "/");
    e.respondWith(Response.redirect(dest, 302));
  }
});
