# Validación — 005 Sugerencia de madurez por foto

Fecha: 10-12-2026. Entorno aislado: copia de trabajo de Claude (Linux, PostgreSQL 16 local, servidor de desarrollo de Django, Chromium 1.x de Playwright sin GPU, 2 núcleos). No es el iPhone ni la tablet.
Referencia de código: sin commit (cambios sobre b07c4fd + asistente y rediseño sin commit). Corrección RF-005-12 agregada el 12-12-2026 con autorización de Gabriel.
Implementación autorizada por Gabriel Del Pino el 10-12-2026 (T-005-01 a T-005-08).

| RF | Prueba / pasos / comando | Esperado | Obtenido | Estado |
|---|---|---|---|---|
| 01, 09 | `pruebas/e2e/vision_sin_conexion.py`: instalar con red, modo sin red, foto de bandeja propia, **Sugerir** | Recuadros y resumen sin solicitudes de red | 97 frutos (21 maduros, 16 rojos, 27 verdes, 33 revisar), 0 solicitudes fallidas, 1,0 s en total y 486 ms el modelo en Chromium | aprobado |
| 02, 03 | `node pruebas/js/vision.test.mjs` con la salida real del modelo | Maduro bajo 0,725 → revisar; nada bajo 0,25 | 7 de 7 casos, mismas 96 detecciones que Python (cuaderno, paso 8) | aprobado |
| 04 | E2E: **Usar sugerencia** | C01 y C02 rellenos y editables | 164,9 g y 278,4 g cargados; C02 corregido a 283,4 g | aprobado |
| 05 | E2E: guardar sin red y leer el registro local | Versión, umbral, conteos, decisión, finales y ms | `corregida`, `frutika-det-v1`, 0,725, finales 164,9 y 283,4 | aprobado |
| 05, 07 | `pytest pruebas/test_vision.py` | Guardar, reenviar sin duplicar, actualizar, descartar inválidas, llegar por `/api/sync/` | 19 de 19 | aprobado |
| 06 | `test_resultado_usa_lo_confirmado` | Sugerencia 0 g, confirmado 80 g → OBJETADO | OBJETADO | aprobado |
| 08 | E2E: borrar el modelo del dispositivo, sin red, pedir sugerencia | Aviso y registro manual habilitado | «No se pudo usar la sugerencia…», Guardar habilitado | aprobado |
| 10 | pytest por rol y E2E del panel | Supervisor, gerente y administrador ven sugerido frente a confirmado; operario 403 | Correcto | aprobado |
| 11 | E2E: cambiar la foto después de la sugerencia | La sugerencia desaparece | Desaparece | aprobado |
| 12 | E2E: valores a mano (7 g y 3 g) → **Usar** → **Ignorar**; luego **Usar** → cambiar la foto | C01 y C02 vuelven a 7 g y 3 g con aviso | Volvieron a 7 y 3; avisos «se restauraron los valores anteriores» y «Se quitaron los valores sugeridos de la foto anterior» | aprobado |
| RLS | `test_aislamiento_por_cliente` | Otro cliente y sin cliente fijado: 0 filas | 0 filas | aprobado |
| NF accesibilidad | axe-core 4.10.3, WCAG 2.2 AA, con la sugerencia visible; `pruebas/e2e/accesibilidad.py` completo | 0 violaciones | 0 y 0 | aprobado |
| NF tiempo | iPhone real en modo avión (T-005-09), fotos de la galería, medición del 12-12-2026 | 3 s o menos | «Listo en 0,3 s (modelo 182 ms)» y «Listo en 0,4 s (modelo 181 ms)» con bandejas de hasta unos 280 frutos. Se leyeron 2 de las ~10 pruebas; las otras capturas no mostraban la línea de tiempo | aprobado (con 2 mediciones legibles) |
| Flujo en iPhone | App instalada en la pantalla de inicio, modo avión, sugerencia, usar, guardar, sincronizar | La inspección llega al panel con sugerido frente a confirmado | L1000: 257 g y 172,5 g aceptados, modelo `frutika-det-v1`, umbral 0,725, 400 ms en el dispositivo, decisión «Aceptada» | aprobado |

## Regresión de la base
- `pytest`: 125 aprobadas (106 anteriores + 19 nuevas), repetido el 12-12-2026 tras la corrección RF-005-12.
- `node pruebas/js/reglas.test.mjs`: 18 de 18. `node pruebas/js/vision.test.mjs`: 7 de 7.
- `pruebas/e2e/flujo_sin_conexion.py`, `resumen_destino.py` y `requisitos_app.py` (PR-24 a PR-26): OK.
- `python manage.py check` sin problemas; `makemigrations --check` sin cambios pendientes.

## Revisión visual
Capturas en `pruebas/evidencias/e2e_vision_*.png` (sugerencia sin red, valores cargados, panel, modelo no disponible). Recuadros con color y trazo distinto para *revisar*, y conteos con texto, no solo color.

## Límites
- Tiempos medidos en Chromium sobre la CPU del entorno de pruebas, no en el teléfono.
- Una sola foto de prueba en el E2E (bandeja propia); el desempeño del modelo está en `pruebas/vision/deteccion/` (737 frutos de 49 bandejas).
- La reducción de la foto en el navegador difiere un poco de la de Python (97 % de coincidencia en el cuaderno).

## Aplicación y reversión
- Migración `calidad.0007_sugerencia_vision` (tabla nueva con RLS). Reversión: `python manage.py migrate calidad 0006`.
- Service worker `frutika-app-v13` (v12 con la corrección RF-005-12; v13 agrega la recepción de lotes): las tablets deben recargar la app una vez con red para descargar el modelo (unos 27 MB).
- No ejecutado: commit, push ni despliegue a Azure (requieren autorización aparte).

- **Fotos que el modelo no maneja bien (probado el 12-12-2026):** en primeros planos de fruta grande y casi toda madura, y en una bandeja de fruta oscura con mucha pruina, el modelo marca bayas rojas y verdes que no existen (por ejemplo 44 % y 68 % de defectos en una muestra casi toda madura) y manda la mayoría de los maduros a revisar. En una bandeja de 1024 × 768 px de fruta madura oscura contó 179 frutos: 1 maduro seguro, 152 a revisar, 18 rojos y 8 verdes, con confianza mediana 0,36 y 0,31 en rojos y verdes. Con mezcla de maduros, rojos y verdes (408 frutos) el resultado concuerda con lo visible. La política «solo maduro» no revisa rojos y verdes dudosos; evaluarla con las 149 fotos propias antes de cambiarla. Declarar la limitación en el informe: foto de bandeja desde arriba y a distancia; la persona corrige antes de guardar.

## Aceptación funcional
Pendiente: revisión de Gabriel y Alan. La medición en el iPhone se hizo el 12-12-2026 (ver arriba).
