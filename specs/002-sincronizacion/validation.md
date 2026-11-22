# 002 · Validación

| Requisito | Prueba | Entorno | Resultado | Evidencia |
|---|---|---|---|---|
| R3 | `test_reenvio_idempotente`: 60 registros enviados 2,5 veces | PostgreSQL 16, 22-11-2026 | Aprobado: 60 en servidor, 0 duplicados | pytest |
| R4 | `test_fusion_por_campo_entre_dos_dispositivos` | idem | Aprobado | pytest |
| R5 | `test_conflicto_mismo_campo_gana_el_mas_reciente` | idem | Aprobado | pytest |
| R6 | `test_rechazo_no_bloquea_el_resto` | idem | Aprobado | pytest |
| R7 | `test_edicion_posterior_crea_version` | idem | Aprobado | pytest |
| R1, R2 | `flujo_sin_conexion.py`: vuelve la red y sincroniza | Chromium, 22-11-2026 | Aprobado | `e2e_03_sincronizado.png` |
| R1 a R8 | Dos celulares reales con cortes de red | Android e iPhone | **Pendiente** | — |
