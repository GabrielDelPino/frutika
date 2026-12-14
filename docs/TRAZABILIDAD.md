# Trazabilidad de requisitos, tareas y pruebas

La trazabilidad permite responder qué requisito se implementó, dónde y con qué evidencia se comprobó.

## Matriz

| Requisito | Tarea(s) | Diseño o código real | Prueba automatizada | Otra evidencia | Estado | Limitaciones |
|---|---|---|---|---|---|---|
| (pendiente) | — | Se completa al pasar las specs 001 a 003 a la plantilla del kit | — | — | — | — |
| RF-005-01, 09 | T-005-01 a 03, 06 | `pwa/app/vision.js`, `vision.worker.js`, `sw.js`, `modelo/`, `vendor/ort/` | `pruebas/e2e/vision_sin_conexion.py` | Capturas `e2e_vision_01*` | Verificado en Chromium | Falta iPhone (T-005-09) |
| RF-005-02, 03 | T-005-02 | `vision.js` (`resumir`, `decodificar`) | `pruebas/js/vision.test.mjs` | Cuaderno de detección, paso 7 | Verificado | Umbral revisable con datos del piloto |
| RF-005-04, 05, 11, 12 | T-005-03, 04 | `pwa/app/app.js`, `index.html`, `sync.js` | `vision_sin_conexion.py` | Captura `e2e_vision_02` | Verificado | — |
| RF-005-05, 06, 07 | T-005-05 | `calidad/models.py` (`SugerenciaVision`), migración 0007, `calidad/sync.py` | `pruebas/test_vision.py` | — | Verificado | — |
| RF-005-08 | T-005-06 | `app.js` (`pedirSugerencia`), `sw.js` | `vision_sin_conexion.py` | Captura `e2e_vision_04` | Verificado | — |
| RF-005-10 | T-005-07 | `panel/views.py`, `panel/templates/panel/detalle.html` | `test_vision.py` (por rol) | Captura `e2e_vision_03` | Verificado | — |

## Reglas

- Durante DOCUMENTAR, marcar rutas y pruebas como «propuestas» o «no ejecutadas».
- Después de implementar, sustituir las propuestas por archivos y pruebas reales.
- No reutilizar resultados ni cantidades de tests de otro proyecto.
- Una prueba puede respaldar más de un requisito; la suma de asociaciones no es un porcentaje de cobertura.
- Un test de backend no demuestra por sí solo interacción JavaScript, diseño adaptable, accesibilidad o legibilidad de un PDF.
- Mantener el detalle reproducible en el documento de validación de la spec, si existe.

## Ejemplo didáctico

> Adaptar al proyecto; no representa evidencia ejecutada.

| Requisito | Tarea(s) | Diseño o código real | Prueba automatizada | Otra evidencia | Estado | Limitaciones |
|---|---|---|---|---|---|---|
| RF-EJ-01 | T-EJ-01 | Vista y control de permisos propuestos | Acceso permitido y denegado | Revisión de enlace en menú | Ejemplo | El menú no sustituye el permiso del servidor |
