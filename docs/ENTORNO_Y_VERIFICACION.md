# Entorno y verificación

Este documento sirve como plantilla para registrar cómo se prepara, ejecuta y verifica el proyecto. Debe adaptarse a las tecnologías, rutas y comandos reales del repositorio.

Los comandos incluidos son ejemplos basados en **Django**, **Tailwind CSS v4** y una posible configuración separada mediante `core/common_settings.py`, `core/settings.py` y `core/test_settings.py`. No debe afirmarse que esa estructura existe sin comprobarla.

## Preparación del entorno

Antes de ejecutar el proyecto:

1. Identificar el lenguaje, framework y versiones reales.
2. Crear o activar el entorno de desarrollo correspondiente.
3. Instalar dependencias desde el archivo usado por el proyecto.
4. Configurar variables de entorno con datos ficticios o credenciales locales seguras.
5. Confirmar el motor de base de datos y los servicios externos requeridos.
6. No reutilizar `.env`, bases de datos, archivos personales ni secretos de otros proyectos.

En un proyecto Python que utilice `requirements.txt`, un comando posible es:

```bash
python -m pip install -r requirements.txt
```

No ejecutar migraciones, crear cuentas ni reemplazar bases de datos como efecto de documentar. Esas acciones requieren una instalación o tarea autorizada y un destino confirmado.

## Configuración Django usada como ejemplo

| Ruta de ejemplo | Responsabilidad esperada |
|---|---|
| `core/common_settings.py` | Configuración compartida entre entornos |
| `core/settings.py` | Configuración normal del proyecto |
| `core/test_settings.py` | Configuración aislada para pruebas |

`core/test_settings.py` es una ruta de archivo. `core.test_settings` es el nombre del módulo Python que podría utilizarse con `--settings`.

Si el proyecto utiliza otro paquete, un único archivo de settings o una estructura diferente, se deben reemplazar estas referencias. No dividir la configuración únicamente para imitar el ejemplo.

## Comandos de verificación de ejemplo

Solo si el proyecto es Django y dispone de `core/test_settings.py`, podrían utilizarse:

```bash
python manage.py check --settings=core.test_settings
python manage.py makemigrations --check --dry-run --settings=core.test_settings
python manage.py test <nombre_app> --settings=core.test_settings
```

Sustituir `<nombre_app>` por una app real o ejecutar la suite definida por el proyecto. Si no existe una configuración aislada, adaptar el comando y documentar cómo se evita utilizar recursos productivos.

`check` no demuestra seguridad completa. `makemigrations --check --dry-run` puede detectar diferencias del modelo sin generar archivos, pero no reemplaza la revisión de compatibilidad ni de datos.

## Tailwind CSS v4 usado como ejemplo

Antes de compilar estilos, comprobar cómo está integrado Tailwind. Puede utilizar npm, Vite, django-tailwind, un binario standalone u otra herramienta.

En algunas configuraciones Django, el comando podría ser:

```bash
python manage.py tailwind build
```

No asumir que ese comando, `@source`, `theme/static_src/src/styles.css` o una ubicación del CSS generado existen en todos los proyectos. Registrar las rutas y el proceso reales.

## Evidencia según el cambio

| Tipo de cambio | Comprobación pertinente |
|---|---|
| Regla de negocio | Entradas válidas, inválidas y límites con datos ficticios |
| Permisos | Acceso permitido y denegado directamente; no solo visibilidad del menú |
| Escrituras relacionadas | Integridad, duplicados y fallos parciales o concurrencia cuando corresponda |
| Formularios o interacción | Errores, teclado, navegación, móvil y conservación del estado |
| Estilos | Compilación real, clases incluidas y revisión visual adaptable |
| PDF o exportación | Contenido, privacidad y documentos cortos y extensos |
| Solo documentación | Enlaces, rutas, fases, coherencia y ausencia de cambios de código no autorizados |

## Registro de resultados

Para cada comprobación indicar:

- Fecha y entorno.
- Comando o procedimiento exacto.
- Resultado obtenido.
- Errores encontrados.
- Parte pendiente o no aplicable.
- Requisito relacionado.

No copiar conteos, comandos exitosos ni resultados desde otro proyecto. Diferenciar siempre entre **ejecutado**, **inspeccionado estáticamente**, **pendiente** y **no aplicable**.
