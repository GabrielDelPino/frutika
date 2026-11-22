# Registro de decisiones

Este archivo conserva decisiones importantes y su motivo. No debe llenarse con cada cambio pequeño ni utilizarse para inventar acuerdos.

## Decisiones confirmadas

| ID | Fecha | Contexto | Alternativas consideradas | Decisión | Motivo | Confirmada por | Specs afectadas | Estado |
|---|---|---|---|---|---|---|---|---|
| D-001 | 2026-11-22 | Prototipo funcional exigido para el 25-11-2026, sin código previo | Seguir el flujo completo del kit (documentar, revisar, autorizar, implementar) / implementar primero y documentar en paralelo | Implementar 001 a 003 en un sprint acelerado y redactar las specs junto con el código; revisión del equipo después de implementar | Plazo de tres días. Desde la spec 004 se sigue el flujo completo | Gabriel Del Pino | 001, 002, 003 | Confirmada |
| D-002 | 2026-11-22 | Servidor para demostración y pruebas con celulares, que exigen HTTPS | Azure for Students / notebook con Docker y túnel | Notebook con Docker y túnel de Cloudflare | Rápido y sin costo; Azure queda para el piloto | Gabriel Del Pino | 001, 002 | Confirmada |
| D-003 | 2026-11-21 | Asistente de IA | API de un proveedor / asistente propio | Asistente propio, sin API de modelo generativo externo | Un proyecto con chatbot por API no fue aprobado el año anterior; el profesor lo pedirá funcional | Gabriel Del Pino | 004 | Confirmada |

## Ejemplo didáctico

> No copiar como decisión real.

| ID | Fecha | Contexto | Alternativas consideradas | Decisión | Motivo | Confirmada por | Specs afectadas | Estado |
|---|---|---|---|---|---|---|---|---|
| D-EJ-001 | AAAA-MM-DD | Se necesitan pruebas aisladas | Un settings único / settings separados | Proponer una configuración de pruebas independiente | Evitar recursos reales durante la suite | Responsable del proyecto | Spec correspondiente | Ejemplo |

## Reglas

- Usar el siguiente ID disponible.
- Conservar decisiones sustituidas como historial e indicar cuál las reemplaza.
- Diferenciar una propuesta de una decisión confirmada.
- Registrar consecuencias, compatibilidad y riesgos cuando sean relevantes.
- No cambiar requisitos para hacerlos coincidir con un error de implementación.
