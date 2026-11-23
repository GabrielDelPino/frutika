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

## Límites y fallos
- La conciliación informó 1 duplicado que no existía (falso positivo de la herramienta: comparaba valores). Corregido el 22-11-2026.
- El servidor aceptaba inspecciones de un mismo lote con variedades distintas y las asignaba a la primera. Corregido: se rechazan con el motivo.
- Las inspecciones de la prueba no tenían variables ni defectos ni fotos: no miden el tiempo con fotos (KPI-04 sigue pendiente).
