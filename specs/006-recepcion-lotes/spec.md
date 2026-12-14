# 006 · Recepción de lotes (rol Recepcionista)

**Paso del flujo del packing:** 1 (recepción y pesaje), antes de la inspección de calidad (paso 2).
**Estado:** implementado en la copia de trabajo, a revisión del equipo. **Fecha:** 2026-12-12.

## Problema
Hasta ahora el operario de control de calidad digitaba también los datos de llegada del lote (guía, productor).
En un packing grande los registra una persona de recepción, que además pesa la fruta y cuenta los bins.
Fuente del cargo: avisos de empleo de recepcionista de planta y de frigorífico en packings chilenos (Ranco Cherries,
Agroindustrial Vista Hermosa, planta de Rancagua); son de cerezas y agroindustria, no de arándanos.

## Reglas
- R1. CUANDO un recepcionista registra un lote (código, variedad, productor, CSG, guía, cuartel, peso en kg y bins), EL SISTEMA lo guarda en la tablet y lo sincroniza cuando hay red, sin duplicarlo si se reenvía.
- R2. CUANDO el lote ya existe, EL SISTEMA completa sus datos de recepción; si la variedad no coincide, lo rechaza con el motivo.
- R3. CUANDO el peso es menor o igual a cero o mayor a 1.000.000 kg, o los bins son menores o iguales a cero o mayores a 100.000, EL SISTEMA rechaza la recepción.
- R4. CUANDO el operario abre una inspección nueva, EL SISTEMA le ofrece los lotes recibidos en los últimos 3 días; al elegir uno se completan variedad, productor, CSG y guía, que quedan bloqueados (solo lectura), y se muestran peso, bins y cuartel.
- R5. SI el lote no fue registrado antes (opción «Otro lote»), ENTONCES el operario puede digitarlo a mano como hasta ahora.
- R6. CUANDO un supervisor, gerente o administrador consulta un lote, EL SISTEMA muestra su peso, bins, cuartel, hora de recepción y quién lo recibió.
- R7. EL SISTEMA no permite al recepcionista registrar inspecciones ni entrar al panel, y no permite a otros roles registrar recepciones.
- R8. EL SISTEMA aísla las recepciones por cliente (RLS), igual que el resto de los datos.
- R9. EL SISTEMA calcula el estado de cada lote a partir de sus inspecciones, sin guardarlo: *recibido* (pendiente de inspección, sin inspecciones), *inspeccionado* (al menos una) y *revisado*, que se muestra como «con corrección del supervisor» (el supervisor corrigió al menos una desde el panel; no implica que todas las inspecciones del lote se hayan revisado). El estado se muestra en la pestaña Lotes del panel (con filtro), en la trazabilidad y en la app; el resultado APROBADO/OBJETADO es otro dato y no cambia con el estado.
- R10. SI un valor numérico de la inspección es físicamente imposible (por ejemplo Brix 140 o bloom 150 %), ENTONCES la tablet lo avisa al digitarlo y el servidor rechaza el registro con el motivo. Los límites no son rangos de calidad: los define el sistema (temperatura −5 a 45 °C, Brix 0 a 30, firmeza 0 a 1000, peso del fruto 0,1 a 10 g, calibre 5 a 30 mm, bloom 0 a 100 %, muestra hasta 100 000 g) y los gramos de defecto no pueden ser negativos.
- R11. CUANDO una inspección queda OBJETADA, EL SISTEMA muestra, en la tablet y en el detalle del panel, los motivos del objetado (tolerancias del destino y calibre mínimo) en un bloque aparte de las alertas de rango, que no objetan.
- R12. EL SISTEMA muestra al gerente, en su inicio, los lotes y kilogramos recibidos (solo lotes con recepción registrada), las inspecciones realizadas, la tasa de aprobación de inspecciones, las objetadas y las alertas pendientes por lote, los defectos más frecuentes (gramos sobre la fruta inspeccionada) y los productores con más inspecciones objetadas (con enlace a sus inspecciones objetadas), con filtros por productor, variedad y fecha. Los datos de demostración incluyen peso, bins y cuartel de cada lote (`cargar_demo`; para una base anterior, `completar_recepcion_demo`). El supervisor mantiene el resumen del día.
- R13. EL SISTEMA muestra al supervisor, en su inicio, una lista «Requieren atención» con las inspecciones objetadas que aún no tienen corrección hecha desde el panel (motivo y botón «Revisar» al detalle), las alertas pendientes por lote y accesos rápidos. La barra superior muestra una etiqueta y un color por rol (Supervisión, Gerencia, Configuración).

## Fuera de alcance
Balanza conectada, tara y peso bruto, conciliación contra la guía de despacho, e inventario de bins.

## Decisiones
- DP-006-01. El rol es adicional y opcional: sin recepcionista, el flujo anterior sigue igual (R5).
- DP-006-03. El estado interno *revisado* equivale a «con corrección del supervisor»: hoy es la única revisión que deja registro, y basta una inspección corregida para que el lote lo muestre. No hay botón «marcar como revisado».
- DP-006-02. La recepción se identifica por el código de lote dentro del cliente, de modo que reenviarla no duplica.
