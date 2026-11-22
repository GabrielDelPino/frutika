# 001 · Validación

| Requisito | Prueba | Entorno | Resultado | Evidencia |
|---|---|---|---|---|
| R4, R5, R6, R7 | `pruebas/js/reglas.test.mjs` (18 casos de borde) | Node 22, 22-11-2026 | Aprobado | salida de consola |
| R4, R5, R6, R7 | `pruebas/test_reglas.py` (mismos casos en el servidor) | Python 3.13, PostgreSQL 16, 22-11-2026 | Aprobado | `pruebas/evidencias/pytest_resultados.xml` |
| R1, R2, R4, R6 | `pruebas/e2e/flujo_sin_conexion.py`: ingreso, registro sin red, recarga sin red | Chromium 1.x con Playwright, red desactivada, 22-11-2026 | Aprobado | `pruebas/evidencias/e2e_01..04` |
| R3 | Cierre y reinicio del dispositivo en modo avión | Android (celular de Alan Rifo) e iPhone | **Pendiente** | — |
| R8 | Foto con la cámara del dispositivo | Dispositivo real | **Pendiente** | — |
