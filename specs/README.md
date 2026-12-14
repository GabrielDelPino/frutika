# Especificaciones por módulo o cambio

Esta carpeta organiza las especificaciones SDD del proyecto. Cada carpeta numerada representa un módulo nuevo, una mejora relevante o un cambio transversal.

Los nombres y números mostrados a continuación son ejemplos didácticos. **La spec 001 no existe ni está autorizada solo por aparecer en este README.**

## Índice

| Número | Módulo / cambio | Ruta de ejemplo             | Estado             | Código autorizado |
| ------ | --------------- | --------------------------- | ------------------ | ----------------- |
| 001    | Registro de inspección sin conexión | `specs/001-registro-sin-conexion/` | Implementado; revisión del equipo pendiente (D-001) | Sí, retroactivo (D-001) |
| 002    | Sincronización sin pérdidas ni duplicados | `specs/002-sincronizacion/` | Implementado; revisión del equipo pendiente (D-001) | Sí, retroactivo (D-001) |
| 003    | Panel web, correcciones y aislamiento | `specs/003-panel-y-aislamiento/` | Implementado; revisión del equipo pendiente (D-001) | Sí, retroactivo (D-001) |
| 004    | Asistente propio y requisitos del SAG | `specs/004-asistente/` | Ver la spec 004 | Ver la spec 004 |
| 005    | Sugerencia de madurez por foto en el dispositivo | `specs/005-vision-madurez/` | Implementado y verificado en entorno de pruebas; falta medir en iPhone (T-005-09) y aceptación del equipo | Sí, T-005-01 a T-005-08 (10-12-2026) |
| 006    | Recepción de lotes (rol Recepcionista) | `specs/006-recepcion-lotes/` | Implementado en la copia de trabajo; revisión del equipo pendiente | Sí (pedido del 12-12) |

Al incorporar specs reales, reemplazar la fila de ejemplo por los registros del proyecto.

El siguiente número será el **primer número libre**. Si todavía no existen especificaciones reales, comenzar por `001`; si ya existen, comprobar la carpeta antes de elegir el siguiente. Una app puede evolucionar mediante varias specs y una spec transversal puede afectar más de un módulo.

## Organización de una spec

Después de recibir un requerimiento concreto, una carpeta podría llamarse:

```text
specs/001-nombre-del-modulo/
```

`001-nombre-del-modulo` es solo un ejemplo de formato. Debe utilizarse el número libre y un nombre relacionado con el cambio real.

| Archivo         | Propósito                                                             | Momento                           |
| --------------- | --------------------------------------------------------------------- | --------------------------------- |
| `spec.md`       | Problema, actores, alcance, requisitos, reglas, permisos y aceptación | Primero                           |
| `plan.md`       | Integración propuesta en el código real, datos, riesgos y pruebas     | Después de la spec                |
| `tasks.md`      | Pasos verificables, dependencias y criterios de terminado             | Después del plan                  |
| `validation.md` | Evidencia real, resultados y pendientes                               | Al validar; no simular resultados |

Si existe una carpeta `_templates`, puede utilizarse como punto de partida, pero las plantillas deben completarse con información real y no conservar ejemplos como requisitos.

## Estados de trabajo

Un flujo posible es:

```text
Borrador documental
→ listo para revisión
→ aprobado para implementar tareas indicadas
→ en implementación
→ verificado técnicamente
→ aceptado por el usuario
```

La existencia de `spec.md`, `plan.md` y `tasks.md` no autoriza automáticamente la implementación. La autorización debe ser explícita y limitarse al alcance o tareas aprobadas.

## Identificadores

Usar identificadores estables vinculados al número de la spec:

- Requisitos: `RF-001-01`, `RF-001-02`, etc.
- Tareas: `T-001-01`, `T-001-02`, etc.

Estos identificadores también son ejemplos del formato. En una spec 004 corresponderían `RF-004-01` y `T-004-01`.

Relacionar requisitos, tareas, código y pruebas en `docs/TRAZABILIDAD.md`, si ese documento forma parte del proyecto. Un criterio de aceptación debe ser observable y no limitarse a «funciona bien».

## Cambios posteriores

- Un cambio pequeño puede actualizar la spec vigente y agregar tareas fechadas.
- Un módulo o alcance independiente puede requerir una spec nueva.
- Una regla sustituida conserva su historia y se registra como decisión.
- No reutilizar un identificador para otro significado.
- Una nueva spec no autoriza implementar, desplegar ni modificar datos productivos.
