# Instrucciones generales para agentes de desarrollo (Frutika)

> Adaptado del kit SDD de la asignatura (v1.0, 2026-09-20). Agente usado: Claude, en Cowork, con revisión y autorización de Gabriel Del Pino y Alan Rifo.

## Propósito

Este archivo orienta a una IA o agente que trabaje dentro del repositorio. Debe adaptarse a la tecnología, estructura, convenciones y reglas reales del proyecto antes de iniciar una implementación.

Los nombres usados en este paquete son ejemplos didácticos. No asumir que existen apps, modelos, roles, rutas, plantillas, comandos o pruebas sin comprobar el repositorio.

## Lectura inicial

1. Leer `README.md`, `CONTEXTO_TECNICO_FRUTIKA.md`, `docs/PROYECTO.md` y `docs/ESTADO_PROYECTO.md`.
2. Inspeccionar la estructura real del proyecto, sus dependencias, configuración y estado de Git.
3. Leer la especificación relacionada con la tarea y solo los documentos técnicos que correspondan.
4. Conservar cambios locales del estudiante y evitar modificaciones ajenas al alcance.

## Primera fase: documentar

Ante un módulo nuevo o un cambio funcional importante:

1. Crear o actualizar `spec.md` con problema, actores, alcance, exclusiones, requisitos, reglas, datos, permisos y criterios de aceptación.
2. Crear o actualizar `plan.md` con la integración técnica propuesta, archivos reales, cambios de datos, riesgos, pruebas y reversión.
3. Crear o actualizar `tasks.md` con tareas pequeñas, identificables y vinculadas a requisitos.
4. Actualizar únicamente los documentos generales afectados.
5. Detenerse antes de programar, salvo que la fase de implementación esté autorizada explícitamente.

Durante la fase documental no crear aplicaciones, código, migraciones, endpoints, dependencias ni pruebas ejecutables. Una propuesta de archivo debe marcarse como propuesta hasta que exista.

## Adaptación obligatoria

Antes de ejecutar comandos o editar código, reemplazar las referencias de ejemplo por las reales:

- Nombre del paquete principal (`core`, `config`, nombre del proyecto u otro).
- Archivo o módulo de configuración.
- Apps o módulos existentes.
- Sistema de permisos y autenticación.
- Plantillas base, rutas estáticas y estructura frontend.
- Comando de pruebas y entorno de ejecución.
- Método de compilación de Tailwind u otra herramienta CSS.

La adaptación a Frutika está en `CONTEXTO_TECNICO_FRUTIKA.md` (no usa Tailwind).

## Implementación autorizada

- Trabajar solo requisitos y tareas autorizados.
- Reutilizar patrones existentes cuando sean adecuados.
- Validar datos y permisos en el servidor, no únicamente en la interfaz.
- Para errores, reproducir primero, corregir la causa y agregar una prueba de regresión pertinente.
- Explicar migraciones, compatibilidad y recuperación cuando se modifique el esquema o información persistente.
- No leer, mostrar ni versionar secretos o datos reales.
- No desplegar, migrar producción, hacer commit o push sin autorización explícita.

## Comandos

No copiar comandos automáticamente. Primero confirmar framework, rutas y configuración. En el contexto Django de ejemplo podrían utilizarse:

En Frutika (adaptado del ejemplo del kit):

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pytest                      # requiere PostgreSQL: las pruebas de RLS no corren en SQLite
node pruebas/js/reglas.test.mjs       # reglas de la tablet
python pruebas/e2e/flujo_sin_conexion.py http://localhost:8000
```

No hay compilación de CSS: la PWA y el panel usan CSS propio sin herramientas. Registrar el comando ejecutado, su resultado y cualquier limitación.

## Validación y cierre

- Comprobar los criterios de aceptación y casos de error relevantes.
- Probar permisos permitidos y denegados mediante acceso directo.
- Revisar regresiones y no declarar una prueba aprobada si no se ejecutó.
- Usar navegador para interacciones y revisión adaptable cuando corresponda.
- Inspeccionar visualmente archivos generados como PDF, imágenes o documentos.
- Actualizar trazabilidad, verificación y estado del proyecto.
- Responder con cambios realizados, evidencia y pendientes.

Una suite exitosa no demuestra por sí sola seguridad, usabilidad ni aceptación del usuario.
