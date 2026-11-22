# Trazabilidad de requisitos, tareas y pruebas

La trazabilidad permite responder qué requisito se implementó, dónde y con qué evidencia se comprobó.

## Matriz

| Requisito | Tarea(s) | Diseño o código real | Prueba automatizada | Otra evidencia | Estado | Limitaciones |
|---|---|---|---|---|---|---|
| (pendiente) | — | Se completa al pasar las specs 001 a 003 a la plantilla del kit | — | — | — | — |

## Reglas

- Durante DOCUMENTAR, marcar rutas y pruebas como «propuestas» o «no ejecutadas».
- Después de implementar, sustituir las propuestas por archivos y pruebas reales.
- No reutilizar resultados ni cantidades de tests de otro proyecto.
- Una prueba puede respaldar más de un requisito; la suma de asociaciones no es un porcentaje de cobertura.
- Un test de backend no demuestra por sí solo interacción JavaScript, diseño adaptable, accesibilidad o legibilidad de un PDF.
- Mantener el detalle reproducible en el documento de validación de la spec, si existe.

## Ejemplo didáctico

> Adaptar al proyecto; no representa evidencia ejecutada.

| Requisito | Tarea(s) | Diseño o código real | Prueba automatizada | Otra evidencia | Estado | Limitaciones |
|---|---|---|---|---|---|---|
| RF-EJ-01 | T-EJ-01 | Vista y control de permisos propuestos | Acceso permitido y denegado | Revisión de enlace en menú | Ejemplo | El menú no sustituye el permiso del servidor |
