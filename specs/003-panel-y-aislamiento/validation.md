# 003 · Validación

| Requisito | Prueba | Resultado | Evidencia |
|---|---|---|---|
| R1, R2 | `test_aislamiento_api_y_base`: 5 registros del cliente A y 3 del B; consulta sin cliente fijado | Aprobado: 0 filas sin cliente; cada cliente ve solo los suyos | pytest, 22-11-2026 |
| R3 | `test_no_se_puede_escribir_en_otro_cliente` | Aprobado | pytest |
| R1 | `test_panel_no_muestra_detalle_ajeno` | Aprobado (404) | pytest |
| R6 | `test_permisos_por_rol` (5 combinaciones) | Aprobado | pytest |
| R5 | `test_alerta_por_lote` | Aprobado | pytest |
| R4, R7 | Revisión manual en el panel | Pendiente de registrar con capturas | — |
