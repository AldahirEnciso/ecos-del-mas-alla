# Ecos del más allá — Blog Estático Automático (GitHub Pages)

Sitio web y blog editorial **100 % estático y aislado** del canal de YouTube [@ecosmasalla](https://www.youtube.com/@ecosmasalla).

## Cómo funciona la automatización (cero mantenimiento y cero riesgo)
- **Sin servidor, sin base de datos y sin contraseñas**: son puros archivos HTML/XML servidos desde GitHub Pages (`/docs`). No existe conexión alguna hacia tu computadora ni hacia cuentas privadas; en el peor caso de una caída externa, solo deja de verse el sitio estático sin afectar tu canal de YouTube.
- **Sincronización automática cada 4 horas**: el workflow [auto-publicar.yml](.github/workflows/auto-publicar.yml) consulta el feed RSS público oficial de YouTube (`https://www.youtube.com/feeds/videos.xml?channel_id=UCyze_rl40_42-ytUS8qc0KA`), cruza cada estreno público contra `data/biblioteca_relatos.json` (que contiene los guiones literarios completos de los relatos y videos largos) y publica automáticamente su artículo SEO con video embebido, capítulos, `sitemap.xml` y `feed.xml`.
- **Ping automático a IndexNow**: avisa a Bing, DuckDuckGo y Yandex cuando sale un artículo nuevo.

## Canales gratuitos que se alimentan solos desde `feed.xml`
Conectar una sola vez `https://aldahirenciso.github.io/ecos-del-mas-alla/feed.xml` en:
1. **Pinterest (Auto-Publish RSS gratuito)** → crea un Pin con miniatura y enlace en automático por cada estreno.
2. **Google Search Console & Bing Webmaster Tools** → enviar `sitemap.xml` una sola vez para indexación orgánica en Google/Bing.
3. **Flipboard / Feedly / Tumblr / Blogger / Telegram (vía RSS/IFTTT gratis)** → republicación sin intervención manual.
4. **Spotify for Creators (Podcast gratuito)** → subir los audios `.m4a` de los videos largos de 18–20 min para capturar audiencia nocturna de podcasts de terror.
