# 002 · Validación

| Requisito | Prueba | Entorno | Resultado | Evidencia |
|---|---|---|---|---|
| R3 | `test_reenvio_idempotente`: 60 registros enviados 2,5 veces | PostgreSQL 16, 22-11-2026 | Aprobado: 60 en servidor, 0 duplicados | pytest |
| R4 | `test_fusion_por_campo_entre_dos_dispositivos` | idem | Aprobado | pytest |
| R5 | `test_conflicto_mismo_campo_gana_el_mas_reciente` | idem | Aprobado | pytest |
| R6 | `test_rechazo_no_bloquea_el_resto` | idem | Aprobado | pytest |
| R7 | `test_edicion_posterior_crea_version` | idem | Aprobado | pytest |
| R1, R2 | `flujo_sin_conexion.py`: vuelve la red y sincroniza | Chromium, 22-11-2026 | Aprobado | `e2e_03_sincronizado.png` |
| R1, R2, R3 | Dos celulares reales: 3 inspecciones en cada uno en modo avión, cierre y reapertura, vuelta de la red y conciliación | Redmi Note 9 Pro (Android 12, Chrome 158) e iPhone (iOS 27.2); servidor Docker en notebook por túnel HTTPS; 22-11-2026 21:44–21:52 | Aprobado: 6/6 registros en el servidor, 0 faltantes; sincronización de 3 registros en 0,5 s (Android) y 2,9 s (iPhone) | `pruebas/evidencias/sincronizacion_dos_dispositivos_2026-11-22.json` y capturas |
| R4, R5 con dispositivos reales | Edición del mismo registro en dos celulares | — | **Pendiente** (probado solo con pruebas automáticas) | — |
| Integridad del lote | Variedad distinta en un lote existente (hallazgo de la prueba real) | pytest, 22-11-2026 | Aprobado tras la corrección | `test_variedad_distinta_en_lote_existente_se_rechaza` |
| R9 | `prueba_restauracion.py`: 2 tablets (Chromium, app real), 5 inspecciones antes del respaldo y 5 con foto después; se borra la base, se restaura y cada tablet concilia | PostgreSQL 16 (1 núcleo, 2 GB) con 38.883 inspecciones; 22-11-2026, 3 corridas | Aprobado 3/3: 20/20 inspecciones y 10/10 fotos en el servidor, 0 duplicados, 0 diferencias. Respaldo 0,4 s (4,9 MB); restauración 1,6 s; servicio de nuevo en 7 s; datos completos en 10 a 17 s | `pruebas/evidencias/restauracion_2026-11-22_*.json` |
| Capacidad (SLA) | Locust: 3 tablets que envían lotes de 50 y 10 usuarios del panel, 3 × 5 min; estrés con 50 usuarios; rampa hasta 200 | Web 1 núcleo y 1,75 GB (como Azure B1), base 1 núcleo y 2 GB; 22-11-2026 | Aprobado en el uso esperado: 0 fallas; panel p95 ≤ 0,40 s; envío de 50 registros p95 1,2 a 2,0 s. Con 50 usuarios: panel p95 0,75 s, envío p95 3,2 s. El panel supera 3 s sobre unos 110 usuarios | `pruebas/evidencias/carga/` |

## Límites y fallos
- La conciliación informó 1 duplicado que no existía (falso positivo de la herramienta: comparaba valores). Corregido el 22-11-2026.
- El servidor aceptaba inspecciones de un mismo lote con variedades distintas y las asignaba a la primera. Corregido: se rechazan con el motivo.
- La primera corrida de la restauración dejó fotos sin reenviar y descargó los registros de todo el cliente. Causas: la conciliación no revisaba fotos y un envío pedido durante otro se descartaba. Corregido y repetido 3 veces.
- Las rutas de las fotos superaban 100 caracteres y Django acortaba el nombre del archivo. Corregido (migración 0005).
- La restauración se midió con `pg_restore` local. En Azure se usaría la restauración a un punto en el tiempo, que crea un servidor nuevo y no se midió. Las fotos no van en el respaldo de la base: quedan en Blob Storage.
- Locust corrió en la misma máquina que el servidor y sin la latencia de Internet; PostgreSQL 16 en vez de 18.
- Las inspecciones de la prueba no tenían variables ni defectos ni fotos: no miden el tiempo con fotos (KPI-04 sigue pendiente).
