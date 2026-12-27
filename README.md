# VREK iOS — ios.vorek.lat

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
