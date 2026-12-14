# 005 — Tareas

Estado: **implementado** (ver validation.md). Fecha: 10-12-2026. Implementación autorizada: **SÍ**, T-005-01 a T-005-08 (Gabriel Del Pino, 10-12-2026).
Orden pensado para la defensa del 22-12-2026: primero lo que demuestra el flujo en el teléfono y después el panel.

| ID | Tarea | RF | Depende de | Terminado cuando |
|---|---|---|---|---|
| T-005-01 | Copiar el modelo y su ficha a `pwa/app/modelo/` y ONNX Runtime Web 1.31.1 a `pwa/app/vendor/ort/`; verificar el SHA-256 | 09 | — | Los archivos existen, la huella coincide con la ficha y la licencia MIT de ONNX Runtime queda anotada |
| T-005-02 | `vision.js` (preparar, decodificar, contar, estimar gramos) y `vision.worker.js` | 01, 02, 03 | 01 | La prueba en Node da las mismas cajas que Python con la salida guardada |
| T-005-03 | Pantalla: botón, lienzo con recuadros, resumen, **Usar sugerencia** e **Ignorar**; descartar la sugerencia al cambiar la foto | 01, 04, 11 | 02 | La sugerencia aparece sin red en Chromium; al cambiar la foto, desaparece |
| T-005-04 | Guardar `sugerencia_vision` con la decisión y enviarla en `sync.js` | 05, 07 | 03 | El registro local la incluye y viaja en el cuerpo del envío |
| T-005-05 | `SugerenciaVision`, migración 0007 con RLS y guardado idempotente en `calidad/sync.py` | 05, 06, 07 | — | pytest: guardar, reenviar sin duplicar, RLS e inválida descartada |
| T-005-06 | Service worker v11 con el modelo y el runtime en *precache*; aviso si el modelo no carga | 08, 09 | 01 | En modo sin red, tras instalar con red, la sugerencia funciona; si se simula una falla, se ve el aviso y el registro manual sigue |
| T-005-07 | Bloque del panel en el detalle de la inspección | 10 | 05 | Un supervisor ve lo sugerido frente a lo confirmado; un operario no entra al panel |
| T-005-08 | E2E sin red, regresión completa y axe-core AA | todos | 03–07 | Todas las pruebas pasan y se registran en `validation.md` con su fecha |
| T-005-09 | Medición en el iPhone real: 10 fotos en modo avión (Gabriel). **Hecha el 12-12-2026: 0,3 s y 0,4 s legibles** | NF tiempo | 06 | Milisegundos anotados en `validation.md`; si supera 3 s, se decide entre 480 px o WebGPU (DP-005-03) |
| T-005-10 | Evidencia: cuaderno ejecutado y `deteccion/` (sin `.pt`) en `pruebas/vision/`; actualizar `LEEME.md`, `docs/TRAZABILIDAD.md` y el índice de specs | — | — | Los archivos están en el repositorio y enlazados desde la spec |

No incluido: despliegue a Azure (se hace junto con el asistente y el rediseño, con autorización aparte), commit y push.
