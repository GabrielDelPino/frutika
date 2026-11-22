# Arquitectura del proyecto

Este documento debe describir la arquitectura **observada realmente**. No es una lista de componentes que deban crearse. Los ejemplos entre paréntesis solo orientan el nivel de detalle.

## Componentes

| Área | Archivos o componentes reales | Responsabilidad | Estado |
|---|---|---|---|
| Configuración | Por inspeccionar | Configuración por entorno | Existente / propuesto |
| Rutas o navegación | Por inspeccionar | Entrada y distribución de solicitudes | Existente / propuesto |
| Autenticación | Por inspeccionar | Inicio de sesión e identidad | Existente / propuesto |
| Autorización | Por inspeccionar | Roles, permisos y propiedad de datos | Existente / propuesto |
| Datos | Por inspeccionar | Modelos, tablas o almacenamiento | Existente / propuesto |
| Presentación | Por inspeccionar | Plantillas, componentes o frontend | Existente / propuesto |
| Estilos | Por inspeccionar | CSS, Tailwind u otra herramienta | Existente / propuesto |
| Pruebas | Por inspeccionar | Configuración, tipos y comandos | Existente / propuesto |

## Contexto técnico de ejemplo

El material supone como ejemplo Django, Tailwind CSS v4 y los archivos:

- `core/common_settings.py`
- `core/settings.py`
- `core/test_settings.py`

Estas rutas no deben registrarse como arquitectura real sin comprobar que existen. Consulta `CONTEXTO_TECNICO_EJEMPLO.md` en la raíz del paquete.

## Actores, identidad y permisos

Documentar:

- Cómo se representa un usuario o actor.
- Qué roles o permisos existen realmente.
- Qué acciones puede realizar cada actor.
- Cómo se controla el acceso directo en el servidor.
- Si existe propiedad del dato y cómo se filtra.

Ocultar una opción del menú no reemplaza el control de acceso del servidor.

## Datos y fronteras

Registrar modelos, entidades o colecciones principales y sus relaciones. Una frontera indica qué responsabilidad pertenece a cada módulo, qué información puede intercambiar y mediante qué interfaz.

| Origen | Destino | Información o contrato | Regla / límite |
|---|---|---|---|
| Por definir | Por definir | Por definir | Por definir |

## Presentación y estilos

Identificar plantillas base, componentes compartidos, páginas públicas/privadas, archivos CSS fuente y proceso de compilación. Si se utiliza Tailwind v4, confirmar la integración real antes de documentar `@source`, npm, Vite, django-tailwind o un binario standalone.

## Configuración y pruebas

Registrar los settings o archivos de entorno reales, cómo se protegen secretos y cómo se aísla la ejecución de pruebas. Si existe `core/test_settings.py`, el módulo Python normalmente se referencia como `core.test_settings`; si no existe, adaptar la estrategia al proyecto.

## Extensión mediante un módulo

Durante la fase DOCUMENTAR se puede proponer:

1. Ampliar un módulo existente o crear uno nuevo.
2. Responsabilidad, datos, dependencias y contratos.
3. Rutas, permisos, validaciones y manejo de errores.
4. Integración con interfaz y navegación.
5. Pruebas, migraciones, compatibilidad y reversión.

Marcar la arquitectura nueva como **propuesta** hasta que sea implementada y verificada.
