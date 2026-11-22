# 003 · Panel web, correcciones y aislamiento entre clientes

**Casos de uso:** UC-10 a UC-13, UC-17, UC-18. **KPI:** KPI-07.

- R1. CUANDO un usuario de un cliente consulta, EL SISTEMA muestra solo datos de su cliente; la base de datos lo impone con seguridad por filas (RLS).
- R2. CUANDO no hay cliente fijado en la sesión de base de datos, EL SISTEMA no devuelve filas.
- R3. CUANDO se intenta guardar un dato que referencia la variedad o el mercado de otro cliente, EL SISTEMA lo rechaza.
- R4. CUANDO un supervisor corrige una inspección, EL SISTEMA exige motivo y guarda la versión anterior.
- R5. CUANDO el promedio de defectos de un lote supera el umbral de su variedad, EL SISTEMA genera una alerta pendiente.
- R6. CUANDO un rol no tiene permiso (por ejemplo, un operario en el panel o un supervisor en rangos), EL SISTEMA lo deniega.
- R7. CUANDO se consulta un lote, EL SISTEMA muestra su camino (productor, CSG, guía, inspecciones, fotos, versiones) y lo exporta en CSV.
