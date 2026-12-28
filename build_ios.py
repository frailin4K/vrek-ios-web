#!/usr/bin/env python3
"""Build VREK iOS PWA (ios.vorek.lat) from the current vrek-web copy.
Same full app + iOS PWA layer: manifest, service worker, apple meta,
splash screens, install hint. Re-run after web changes to re-sync."""
import json, shutil
from pathlib import Path
from PIL import Image

SRC = Path.home() / "workspace/vrek-web"
DST = Path.home() / "workspace/vrek-ios-web"
DST.mkdir(parents=True, exist_ok=True)

# assets
if (DST / "assets").exists():
    shutil.rmtree(DST / "assets")
shutil.copytree(SRC / "assets", DST / "assets")
(DST / "CNAME").write_text("ios.vorek.lat\n")

# icons from official favicon (512)
fav = Image.open(SRC / "assets/favicon.png").convert("RGBA")
icons = DST / "assets/icons"; icons.mkdir(exist_ok=True)
for size in (180, 192, 512):
    fav.resize((size, size), Image.LANCZOS).save(icons / f"icon-{size}.png")
# maskable: icon at 80% on black
for size in (192, 512):
    canvas = Image.new("RGBA", (size, size), (7, 7, 7, 255))
    inner = int(size * 0.8)
    canvas.alpha_composite(fav.resize((inner, inner), Image.LANCZOS),
                           ((size - inner) // 2, (size - inner) // 2))
    canvas.save(icons / f"maskable-{size}.png")

# splash screens: logo centered on #070707 (common iPhone/iPad sizes)
logo = Image.open(SRC / "assets/logo.png").convert("RGBA")
splash_sizes = [(750,1334),(828,1792),(1125,2436),(1170,2532),(1179,2556),
                (1242,2688),(1290,2796),(1536,2048),(1668,2388),(2048,2732)]
splash = DST / "assets/splash"; splash.mkdir(exist_ok=True)
for w, h in splash_sizes:
    canvas = Image.new("RGBA", (w, h), (7, 7, 7, 255))
    lw = int(w * 0.52); lh = int(logo.height * lw / logo.width)
    canvas.alpha_composite(logo.resize((lw, lh), Image.LANCZOS),
                           ((w - lw) // 2, (h - lh) // 2))
    canvas.convert("RGB").save(splash / f"splash-{w}x{h}.png", optimize=True)

manifest = {
  "name": "VREK", "short_name": "VREK",
  "description": "VREK en tu iPhone: películas, series, anime, novelas y WWE, sincronizado con tu cuenta.",
  "id": "/", "start_url": "/app", "scope": "/",
  "display": "standalone", "orientation": "any",
  "background_color": "#070707", "theme_color": "#070707",
  "lang": "es", "dir": "ltr", "categories": ["entertainment"],
  "icons": [
    {"src": "/assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
    {"src": "/assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
    {"src": "/assets/icons/maskable-192.png", "sizes": "192x192", "type": "image/png", "purpose": "maskable"},
    {"src": "/assets/icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}
  ],
  "screenshots": [
    {"src": "/assets/inicio.jpg", "sizes": "416x900", "type": "image/jpeg",
     "form_factor": "narrow", "label": "Inicio de VREK"}
  ],
  "shortcuts": [
    {"name": "Inicio", "url": "/app", "icons": [{"src": "/assets/icons/icon-192.png", "sizes": "192x192"}]},
    {"name": "Buscar", "url": "/app/buscar", "icons": [{"src": "/assets/icons/icon-192.png", "sizes": "192x192"}]},
    {"name": "Mi lista", "url": "/app/mi-lista", "icons": [{"src": "/assets/icons/icon-192.png", "sizes": "192x192"}]}
  ]
}
(DST / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))

sw = r"""/* VREK iOS PWA service worker: app shell offline, network-first pages. */
const VERSION = "vrek-ios-2026-12-28-1";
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
"""
(DST / "sw.js").write_text(sw)

splash_links = "\n".join(
  f'<link rel="apple-touch-startup-image" media="(device-width: {w//3}px) and (device-height: {h//3}px) and (-webkit-device-pixel-ratio: 3)" href="/assets/splash/splash-{w}x{h}.png">'
  if w % 3 == 0 and h % 3 == 0 else
  f'<link rel="apple-touch-startup-image" media="(device-width: {w//2}px) and (device-height: {h//2}px) and (-webkit-device-pixel-ratio: 2)" href="/assets/splash/splash-{w}x{h}.png">'
  for w, h in splash_sizes)

HEAD = f"""
<meta name="theme-color" content="#070707">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="VREK">
<meta name="application-name" content="VREK">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" sizes="180x180" href="/assets/icons/icon-180.png">
{splash_links}
<style id="vrek-ios-pwa-css">
html,body{{overscroll-behavior:none;-webkit-touch-callout:none}}
/* iOS standalone: logo/campana/avatar BIEN por debajo de la barra de
   estado/Dynamic Island. max() con mínimo fijo porque en la PWA ya
   instalada env(safe-area-inset-top) puede venir en 0 (iOS cachea las
   metas al instalar) y entonces no bajaba nada. */
:root{{--vrek-safe-top:max(env(safe-area-inset-top),48px)}}
html.vrek-standalone .app-top{{height:calc(70px + var(--vrek-safe-top))!important;
 padding-top:calc(20px + var(--vrek-safe-top))!important;
 align-items:flex-start!important}}
html.vrek-standalone .pick-bell{{top:calc(16px + var(--vrek-safe-top))!important}}
html.vrek-standalone .detail-back{{top:calc(84px + var(--vrek-safe-top))!important}}
html.vrek-standalone .wa-head{{padding-top:calc(12px + var(--vrek-safe-top))!important}}
@media(orientation:landscape){{
 html.vrek-standalone .app-top{{height:calc(62px + max(env(safe-area-inset-top),10px))!important;
  padding-top:calc(14px + max(env(safe-area-inset-top),10px))!important}}
}}
/* Navegación inferior bien baja, pegada al borde sin tapar el indicador */
html.vrek-standalone .app-bottom{{padding-top:4px!important;
 padding-bottom:max(0px,calc(env(safe-area-inset-bottom) - 22px))!important}}
html.vrek-standalone .app-bottom a{{min-height:44px!important;padding-bottom:0!important}}
@media(max-width:700px){{
 html.vrek-standalone .notif-panel{{top:calc(88px + var(--vrek-safe-top))!important}}
}}
body{{touch-action:manipulation;-webkit-user-select:none;user-select:none}}
input,textarea,select,[contenteditable]{{-webkit-user-select:text;user-select:text}}
#vrek-install-hint{{position:fixed;left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom));z-index:99999;
 background:rgba(22,22,24,.92);-webkit-backdrop-filter:blur(18px);backdrop-filter:blur(18px);
 border:1px solid rgba(255,255,255,.12);border-radius:20px;padding:14px 16px;color:#f6f6f6;
 font-family:Manrope,system-ui,sans-serif;box-shadow:0 18px 50px rgba(0,0,0,.55);
 display:flex;gap:12px;align-items:center;animation:vrekHintIn .45s cubic-bezier(.2,.9,.25,1)}}
@keyframes vrekHintIn{{from{{transform:translateY(24px);opacity:0}}to{{transform:none;opacity:1}}}}
#vrek-install-hint img{{width:46px;height:46px;border-radius:11px;flex:none}}
#vrek-install-hint b{{display:block;font-size:15px}}
#vrek-install-hint span{{display:block;font-size:13px;color:rgba(255,255,255,.66);line-height:1.35;margin-top:2px}}
#vrek-install-hint button{{flex:none;border:0;background:rgba(255,255,255,.1);color:#fff;width:30px;height:30px;
 border-radius:50%;font-size:15px;line-height:1}}
</style>
"""

BODY_JS = r"""
<script id="vrek-ios-pwa-js">
(() => {
  const standalone = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
  if (standalone) document.documentElement.classList.add("vrek-standalone");
  if ("serviceWorker" in navigator) {
    let hadController = !!navigator.serviceWorker.controller, reloading = false;
    navigator.serviceWorker.addEventListener("controllerchange", () => {
      if (hadController && !reloading) { reloading = true; location.reload(); }
      hadController = true;
    });
    const registerSW = () =>
      navigator.serviceWorker.register("/sw.js?v=2026-12-27-3",
        { scope: "/", updateViaCache: "none" })
        .then(reg => reg.update()).catch(() => {});
    window.addEventListener("load", registerSW);
    window.addEventListener("pageshow", registerSW);
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden) registerSW();
    });
  }
  // Install hint: only iPhone/iPad Safari, not installed, not dismissed.
  const ua = navigator.userAgent;
  const isIOS = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  const isSafari = /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS|OPiOS/.test(ua);
  let dismissed = false;
  try { dismissed = localStorage.getItem("vrek-ios-hint") === "1"; } catch (e) {}
  if (isIOS && isSafari && !standalone && !dismissed) {
    setTimeout(() => {
      if (document.getElementById("vrek-install-hint")) return;
      const el = document.createElement("div");
      el.id = "vrek-install-hint";
      el.innerHTML = '<img src="/assets/icons/icon-192.png" alt="">' +
        '<div><b>Instala VREK en tu iPhone</b>' +
        '<span>Toca Compartir y luego «Añadir a pantalla de inicio». Queda como una app, a pantalla completa.</span></div>' +
        '<button aria-label="Cerrar">✕</button>';
      el.querySelector("button").addEventListener("click", () => {
        el.remove();
        try { localStorage.setItem("vrek-ios-hint", "1"); } catch (e) {}
      });
      document.body.appendChild(el);
    }, 1400);
  }
})();
</script>
"""

html = (SRC / "index.html").read_text(encoding="utf-8")
html = html.replace('<meta name="viewport" content="width=device-width, initial-scale=1">',
  '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, maximum-scale=1, user-scalable=no">'
  + HEAD, 1)
assert "vrek-ios-pwa-css" in html and "manifest.webmanifest" in html
html = html.replace("</body>", BODY_JS + "</body>", 1)
assert "vrek-ios-pwa-js" in html
(DST / "index.html").write_text(html, encoding="utf-8")
(DST / "404.html").write_text(html, encoding="utf-8")

(DST / "README.md").write_text("""# VREK iOS — ios.vorek.lat

PWA instalable de VREK para iPhone/iPad, sin App Store ni licencia:
Safari → Compartir → «Añadir a pantalla de inicio». Abre a pantalla
completa (standalone), con icono, splash, áreas seguras y la misma
cuenta/perfiles sincronizados por Supabase que la web, PC y Android.

- Misma app completa que vorek.lat (copia sincronizada con `build_ios.py`;
  volver a correrlo y republicar cuando la web cambie).
- Capa iOS: `manifest.webmanifest`, `sw.js` (shell offline, páginas
  network-first), metas Apple, splash por tamaño y aviso de instalación
  solo en Safari sin instalar.
- Hosting: GitHub Pages, rama `main`, dominio `ios.vorek.lat` (CNAME).
- Solo clave publicable de Supabase; sin secretos. Sin reproductor de
  fuente restringida: igual que la web oficial.
""", encoding="utf-8")
print("built", DST, "index", len(html))
