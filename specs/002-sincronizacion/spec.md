# 002 · Sincronización sin pérdidas ni duplicados

**Casos de uso:** UC-08, UC-09. **KPI:** KPI-03, KPI-04.

## Requisitos
- R1. CUANDO vuelve la red o el operario pulsa sincronizar, EL SISTEMA envía los registros pendientes en lotes de hasta 50.
- R2. CUANDO el servidor confirma un registro, EL SISTEMA lo marca como sincronizado; si no confirma, queda pendiente y se reintenta con espera creciente (5 s a 2 min).
- R3. CUANDO un registro llega dos veces (confirmación perdida o reenvío), EL SISTEMA no lo duplica ni lo modifica.
- R4. CUANDO dos dispositivos cambian campos distintos del mismo registro, EL SISTEMA conserva ambos cambios.
- R5. CUANDO dos dispositivos cambian el mismo campo, EL SISTEMA conserva el cambio más reciente y registra el conflicto con ambos valores.
- R6. CUANDO un registro no pasa las validaciones del servidor, EL SISTEMA lo rechaza con el motivo, sin bloquear el resto del lote.
- R7. CUANDO un registro cambia en el servidor, EL SISTEMA guarda la versión anterior.
- R8. CUANDO el registro se edita en la tablet mientras se envía, EL SISTEMA no lo marca como sincronizado y lo reenvía.
- R9. CUANDO el servidor se restaura a un estado anterior y la conciliación detecta registros confirmados que ya no están en el servidor, EL SISTEMA los vuelve a pendiente, con sus fotos, y los reenvía sin duplicarlos.

## Revisión y cambios
- 22-11-2026: se agrega R9 para cumplir la meta de continuidad del SLA (restaurar sin perder inspecciones). Pedido y autorizado por Gabriel Del Pino en la conversación del 22-11-2026, junto con la prueba de restauración.
- 22-11-2026: correcciones encontradas al ejecutar la prueba de restauración (sin cambiar el alcance):
  la conciliación compara solo los registros de la propia tablet (antes descargaba los de todo el cliente);
  también revisa las fotos ya enviadas y reenvía las que falten; un envío pedido mientras otro está en curso
  ya no se descarta, se repite al terminar; dos envíos ya no pueden comenzar a la vez.
