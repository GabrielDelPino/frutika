# Registro de decisiones

Este archivo conserva decisiones importantes y su motivo. No debe llenarse con cada cambio pequeño ni utilizarse para inventar acuerdos.

## Decisiones confirmadas

| ID | Fecha | Contexto | Alternativas consideradas | Decisión | Motivo | Confirmada por | Specs afectadas | Estado |
|---|---|---|---|---|---|---|---|---|
| D-001 | 2026-11-22 | Prototipo funcional exigido para el 25-11-2026, sin código previo | Seguir el flujo completo del kit (documentar, revisar, autorizar, implementar) / implementar primero y documentar en paralelo | Implementar 001 a 003 en un sprint acelerado y redactar las specs junto con el código; revisión del equipo después de implementar | Plazo de tres días. Desde la spec 004 se sigue el flujo completo | Gabriel Del Pino | 001, 002, 003 | Confirmada |
| D-002 | 2026-11-22 | Servidor para demostración y pruebas con celulares, que exigen HTTPS | Azure for Students / notebook con Docker y túnel | Notebook con Docker y túnel de Cloudflare | Rápido y sin costo; Azure queda para el piloto | Gabriel Del Pino | 001, 002 | Confirmada |
| D-003 | 2026-11-21 | Asistente de IA | API de un proveedor / asistente propio | Asistente propio, sin API de modelo generativo externo | Un proyecto con chatbot por API no fue aprobado el año anterior; el profesor lo pedirá funcional | Gabriel Del Pino | 004 | Confirmada |
| D-004 | 2026-12-07 | Alcance del asistente (spec 004) | Más países, o solo los documentados con fuente / usuarios del asistente: operario o solo oficina | Tres mercados (Estados Unidos, China y Corea del Sur) para arándano fresco; asistente para supervisor, gerente y administrador; el operario solo ve el resumen del destino en la tablet; sin respuesta sin fuente y con abstención que remite al buscador del SAG; sin modelo generativo (D-003) | Cada país se cura a mano desde el buscador del SAG y el asistente debe poder citar la fuente; el SAG no ofrece descarga masiva | Gabriel Del Pino (Alan Rifo por validar) | 004 | Confirmada |
| D-005 | 2026-12-07 | Región del huerto: Estados Unidos la usa y `Lote` no la guarda (DP-004-01) | Agregar la región al lote / solo advertir | La spec 004 no agrega la región; el asistente informa la regla y advierte que hay que verificarla | Evita cambiar el modelo, la sincronización y la tablet dentro de esta spec; puede ser una spec posterior | Gabriel Del Pino (Alan Rifo por validar) | 004 | Confirmada |
| D-006 | 2026-12-07 | Vínculo entre el destino del cliente y el país de la ficha (DP-004-02) | Campo nuevo en `Mercado` / coincidencia por nombre | Campo opcional `pais_sag` en `Mercado`, con migración | Más claro y no depende de cómo cada cliente escriba el nombre del destino | Gabriel Del Pino (Alan Rifo por validar) | 004 | Confirmada |
| D-007 | 2026-12-07 | Tabla de requisitos del SAG (DP-004-05) | Tabla por cliente con RLS / tabla común | `RequisitoSAG` común a todos los clientes, sin `cliente_id`; `ConsultaAsistente` sigue por cliente con RLS | Es información pública del SAG, igual para todos; evita duplicarla por cliente | Gabriel Del Pino (Alan Rifo por validar) | 004 | Confirmada |
| D-008 | 2026-12-07 | Metas del asistente (DP-004-06) | Fijar números ahora / conciliarlos con el KPI del informe | Las metas de exactitud, abstención y tiempo se definen con el KPI del asistente del informe; mientras tanto la evaluación mide y no declara aprobado | No inventar metas sin respaldo | Gabriel Del Pino (Alan Rifo por validar) | 004 | Confirmada |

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
