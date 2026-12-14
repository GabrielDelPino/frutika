# Estado y punto de reanudación

| Campo | Estado actual |
|---|---|
| Fecha | 2026-12-07 |
| Proyecto / módulo | Frutika: specs 001, 002 y 003 |
| Fase autorizada | VALIDAR (001 a 003); 004 IMPLEMENTAR hasta T-004-07 (autorizado el 2026-12-07 y 2026-12-08; sin despliegue) |
| Spec y tareas activas | 004 con datos, modelos, motor, consultas del packing, pantalla del panel y resumen en la tablet implementados (`specs/004-asistente/`; pytest 106 passed en base de prueba, sin commit ni despliegue); 002-T6 (tiempo con fotos y red limitada) sigue pendiente |
| Cambio solicitado | Prototipo funcional para el 25-11-2026 |
| Trabajo previo preservado | No había código previo |
| Trabajo realizado | Implementación de 001 a 003 por el agente (Claude) el 22-11-2026, a pedido del equipo, con las specs redactadas junto con el código (ver D-001) |
| Evidencia disponible | pytest 33 aprobadas, node 18 casos, recorrido Playwright, iPhone y Android reales, dos dispositivos, carga (Locust, capacidad Azure B1) y restauración 3/3 (ver `validation.md` de cada spec) |
| Pendientes o bloqueos | Revisión de las specs 001 a 003 por el equipo; tablet Lenovo; edición concurrente con dispositivos reales; revisión de la spec 004 y validación de Alan Rifo del cuestionario |
| Siguiente paso seguro | Decidir cómo mostrarlo en la demo del 9-12; pedir autorización para la evaluación (T-004-09) y, aparte, el despliegue |
| Rama / commit | `main` |
