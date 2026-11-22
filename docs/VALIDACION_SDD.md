# Validación de la documentación SDD

Usa este archivo para registrar la revisión documental de una entrega. No copiar fechas, hashes, conteos ni resultados de otro proyecto.

## Identificación

| Campo | Valor |
|---|---|
| Fecha | AAAA-MM-DD |
| Proyecto | Por definir |
| Spec o alcance revisado | Por definir |
| Fase autorizada | Por definir |
| Responsable de la revisión | Por definir |

## Fuentes revisadas

Registrar archivos, versión o commit cuando corresponda. No incluir secretos ni datos personales.

| Fuente | Identificación | Uso en la validación |
|---|---|---|
| Repositorio | Por definir | Código y estructura reales |
| Requerimiento | Por definir | Alcance y reglas solicitadas |
| Spec / plan / tareas | Por definir | Coherencia documental |

## Controles documentales

| Control | Resultado | Evidencia | Límite o pendiente |
|---|---|---|---|
| Requisitos identificados y verificables | No ejecutado | — | — |
| Alcance y exclusiones coherentes | No ejecutado | — | — |
| Plan vinculado a archivos reales o propuestas marcadas | No ejecutado | — | — |
| Tareas relacionadas con requisitos | No ejecutado | — | — |
| Roles, datos y casos límite cubiertos | No ejecutado | — | — |
| Enlaces y referencias válidos | No ejecutado | — | — |
| Estado y trazabilidad actualizados | No ejecutado | — | — |

## Controles técnicos, si fueron autorizados

| Comando o revisión | Entorno | Resultado real | Observaciones |
|---|---|---|---|
| Por definir | Por definir | No ejecutado | No inventar resultados |

En el ejemplo Django podría existir `python manage.py test --settings=core.test_settings`, pero solo debe registrarse si el archivo y el módulo existen y el comando fue ejecutado realmente.

## Conclusión

Indicar qué quedó validado, qué no se comprobó y quién debe realizar la aceptación funcional. Una validación documental no equivale a pruebas funcionales, auditoría de seguridad ni aprobación del usuario final.
