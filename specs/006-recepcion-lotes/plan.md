# 006 · Plan

| Archivo | Cambio |
|---|---|
| `core/models.py`, `core/migrations/0003_rol_recepcionista.py` | Rol `recepcionista` y permiso `recibir`. |
| `calidad/models.py`, `calidad/migrations/0008_recepcion_lote.py` | Campos de recepción en `Lote` (cuartel, peso_kg, bins, recibido_en, recibido_por); la RLS del lote ya existe. |
| `calidad/recepcion.py` | `recibir_lotes`: validación e idempotencia por código de lote. |
| `api/views.py`, `api/urls.py` | `POST /api/recepciones/`; el catálogo incluye `lotes` (últimos 3 días); el ingreso acepta al recepcionista. |
| `pwa/app/db.js` | IndexedDB versión 2 con el almacén `recepciones` (las tablets con la versión 1 conservan sus datos). |
| `pwa/app/sync.js` | Envía recepciones pendientes antes de las inspecciones. |
| `pwa/app/index.html`, `app.js` | Pantalla de recepción y selector de lote recibido en el formulario del operario. |
| `pwa/app/sw.js` | Versión `frutika-app-v14` (v14: etiquetas de estado del lote; v15: límites de plausibilidad; v16: motivos del objetado; v17: texto «con corrección del supervisor»). |
| `panel/templates/panel/detalle.html`, `trazabilidad.html` | Muestran peso, bins, cuartel y quién recibió. |
| `core/management/commands/cargar_demo.py` | Usuario `recepcion` (y `recepcion_b`). |
