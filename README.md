# The Atlas — revista cultural personal

App web instalable en Android y alojable gratis en GitHub Pages. **Solo muestra artículos reales de fuentes originales**: se muestran el título, un breve extracto del RSS, imagen proporcionada por la fuente, y un enlace al sitio original. Nunca se genera el contenido mediante IA. Los RSS pueden contener temas de actualidad: el filtro político es heurístico, no infalible.

## Publicación gratuita

1. Crear repositorio **público** `the-atlas` y cargar **todos los archivos** de este ZIP, manteniendo las carpetas `docs`, `scripts` y `.github/workflows`.
2. En **Settings → Pages → Build and deployment**, elegir **Deploy from a branch**, `main`, `/docs`, guardar.
3. En **Actions → Update The Atlas articles → Run workflow**, ejecutar la primera recopilación manualmente. El proceso puede tardar varios minutos y algunos RSS pueden no responder. Volver a abrir la app y actualizar el contenido.
4. Abrir `https://USUARIO.github.io/the-atlas/` en Chrome Android → menú ⋮ → `Añadir a pantalla de inicio` / `Instalar aplicación`.

Las actualizaciones posteriores están programadas para dos momentos al día, **sin garantías de puntualidad**. GitHub puede desactivar los flujos programados por inactividad, y los proveedores RSS pueden dejar de funcionar. Los favoritos y estados de lectura se guardan **solo en el navegador de cada dispositivo**.

## Archivo
- `docs/`: aplicación y archivos públicos de catálogo.
- `scripts/collect.py`: lector de feeds (solo librería estándar Python).
- `sources.json`: 294 feeds candidatos, no todos verificados.
- `.github/workflows/refresh.yml`: trabajo diario GitHub Actions.

## Límites
- El repositorio es público para usar Pages en el plan gratuito.
- Las imágenes se sirven desde las webs originales y pueden faltar o bloquearse.
- La lectura completa ocurre en la web original por respeto a los derechos de autor.
- No se garantiza una cuota de 30 artículos hasta que haya 30 artículos reales y aceptados por el filtro.
- Los proveedores pueden exigir cookies, suscripciones o bloquear consultas.
