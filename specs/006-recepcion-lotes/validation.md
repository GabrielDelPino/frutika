# 006 · Validación (12-12-2026, entorno de la nube)

«Aprobado» significa que pasaron las pruebas automáticas (pytest, JavaScript, navegador y accesibilidad). No incluye la prueba en celulares reales (T-006-07) ni la aceptación del equipo, que siguen pendientes.

| Regla | Evidencia | Resultado (pruebas automáticas) |
|---|---|---|
| R1 | `test_recepcion_crea_lote_y_es_idempotente`; e2e: guardar sin red, recargar, sincronizar | Aprobado |
| R2 | `test_recepcion_con_otra_variedad_en_lote_existente_se_rechaza`, `test_la_recepcion_completa_un_lote_creado_antes_por_el_operario` | Aprobado |
| R3 | `test_recepcion_rechaza_datos_invalidos` (7 casos) | Aprobado |
| R4, R5 | e2e `recepcion.py` (el operario elige el lote, se completan y bloquean los datos, y con «Otro lote» vuelven a ser editables); `flujo_sin_conexion.py` (lote digitado a mano) | Aprobado |
| R6 | `test_panel_muestra_la_recepcion_en_trazabilidad`; e2e paso 7 | Aprobado |
| R7 | `test_permisos_por_rol`, `test_recepcionista_no_registra_inspecciones_ni_entra_al_panel` | Aprobado |
| R8 | `test_aislamiento_entre_clientes` | Aprobado |
| R9 | `pruebas/test_estados_lote.py` (7): regla, pendiente→inspeccionado→revisado, resultado intacto, catálogo, lista y filtro, aislamiento y permisos, trazabilidad | Aprobado |

| R10 | `test_limites_de_plausibilidad` (18), `test_muestra_maxima_y_gramos_negativos`, `test_valor_imposible_se_rechaza_y_no_bloquea_el_resto`; `node pruebas/js/reglas.test.mjs` (29 de 29); en la app, Brix 140 muestra «fuera de lo posible» | Aprobado |
| R11 | `test_detalle_del_panel_separa_motivos_del_objetado_de_las_alertas_de_rango`; 5 casos nuevos en `pruebas/test_reglas.py` y 4 en `reglas.test.mjs` (rango y mercado a la vez, solo rango, cuatro motivos, límites exactos) | Aprobado |
| R12 | `pruebas/test_panel_gerente.py` (10): rol y vista, totales y aprobación, tarjetas y alertas, defectos, filtros, orden y enlace de productores, fecha inválida y sin datos, aislamiento por cliente, datos de demostración con recepción | Aprobado |
| R13 | `pruebas/test_inicio_supervisor.py` (3): objetada con motivo y enlace, corregir la saca de la lista, mensaje vacío y etiqueta por rol | Aprobado |

Accesibilidad (axe, WCAG 2.2 AA): 0 violaciones, incluida «App: recepción de lotes».
Hallazgo corregido durante la prueba: una sincronización que terminaba mientras se escribía borraba la variedad elegida
en el formulario de recepción; ahora se conserva.
Pendiente: T-006-07 en celulares reales y revisión del equipo.
