# 001 · Validación

| Requisito | Prueba | Entorno | Resultado | Evidencia |
|---|---|---|---|---|
| R4, R5, R6, R7 | `pruebas/js/reglas.test.mjs` (18 casos de borde) | Node 22, 22-11-2026 | Aprobado | salida de consola |
| R4, R5, R6, R7 | `pruebas/test_reglas.py` (mismos casos en el servidor) | Python 3.13, PostgreSQL 16, 22-11-2026 | Aprobado | `pruebas/evidencias/pytest_resultados.xml` |
| R1, R2, R4, R6 | `pruebas/e2e/flujo_sin_conexion.py`: ingreso, registro sin red, recarga sin red | Chromium 1.x con Playwright, red desactivada, 22-11-2026 | Aprobado | `pruebas/evidencias/e2e_01..04` |
| R3 | `/prueba/` instalada como app web: 3 corridas de 60 registros con foto simulada de 300 KB, cierre de la app y reinicio del teléfono en modo avión, apertura sin red y verificación SHA-256; reinicio confirmado por quien ejecutó la prueba | iPhone de Gabriel Del Pino, iOS 27.2 (confirmado en Ajustes; el agente de usuario informa 18_7), Safari 27.2, app web instalada, persistencia concedida, 22-11-2026 18:52–19:04 UTC | Aprobado: 180/180 registros íntegros y 180 fotos; la app abrió sin red tras el reinicio | `pruebas/evidencias/prueba_almacenamiento_iphone_2026-11-22.json` y capturas |
| R3 | Misma prueba | Android (celular de Alan Rifo) | **Pendiente** | — |
| R8 | Foto con la cámara del dispositivo | Dispositivo real | **Pendiente** | — |

## Límites y fallos
- En el iPhone, la primera instalación no alcanzó a activar el service worker y la app no abrió sin red; tras reinstalar y abrir dos veces con red quedó activo. Se debe indicar en el manual de usuario.
- La cifra de uso de `storage.estimate()` en Safari (0,9 MB con 180 fotos de 300 KB) no refleja el tamaño real; no se usa como evidencia.
- El botón Borrar de la página de prueba no eliminaba la base porque la conexión seguía abierta. Corregido el 22-11-2026 (se cierra antes de borrar).
- Cada reinicio del túnel cambia la dirección y el teléfono la trata como otra app: no reiniciar el servidor durante una prueba.
