# Política de Seguridad — Ecos del más allá (Sitio Estático)

## Arquitectura aislada de superficie mínima
Este repositorio publica un sitio **100 % estático** (HTML, CSS y XML) a través de GitHub Pages (`/docs`):
- **Sin backend, sin PHP, sin base de datos y sin inicio de sesión**: elimina toda la superficie de ataque clásica (SQLi, RCE, secuestro de panel de administración, plugins vulnerables).
- **Sin secretos ni credenciales**: el flujo de sincronización lee únicamente el feed público oficial de YouTube (`feeds/videos.xml`), sin API keys, sin cookies y sin conexión a cuentas privadas ni equipos locales.
- **Content-Security-Policy (CSP) estricta**: cada página HTML restringe orígenes permitidos a `'self'`, Google Fonts, miniaturas de `i.ytimg.com` y reproductores `youtube-nocookie.com`.
- **Sanitización estricta en generación**: todos los textos externos pasan por `html.escape`, los identificadores de video se validan contra `^[A-Za-z0-9_-]{11}$` y únicamente se aceptan URLs de miniaturas de dominios oficiales de YouTube.
- **Permisos mínimos en GitHub Actions**: el workflow declara `permissions: {}` a nivel global y concede `contents: write` únicamente al job que actualiza `docs/` y `data/publicados.json`, tras comprobar que no existan secretos filtrados.

## Impacto en caso de incidente
En caso de caída externa o eliminación del sitio estático, únicamente dejaría de ser accesible el blog espejo sin ningún impacto sobre el canal de YouTube, credenciales o sistemas locales.
