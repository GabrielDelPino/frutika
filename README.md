# Frutika · Prototipo

Control de calidad de arándano en packing: registro en tablet **sin conexión**, sincronización sin pérdidas ni
duplicados, panel web con trazabilidad, asistente propio que cita sus fuentes y aislamiento entre clientes.
Proyecto de título TIHI84, INACAP (Gabriel Del Pino y Alan Rifo).

Repositorio: https://github.com/GabrielDelPino/frutika

| Parte | Tecnología | Dirección |
|---|---|---|
| App de terreno (PWA) | HTML, CSS y JavaScript; IndexedDB, service worker y visión con ONNX Runtime Web | `/app/` |
| Prueba de almacenamiento persistente | Página independiente | `/prueba/` |
| Panel web y asistente | Django 5.2 (plantillas) | `/panel/` |
| API | Django REST Framework 3.18 | `/api/` |
| Base de datos | PostgreSQL 18 con seguridad por filas (RLS) | — |

## Requisitos

- **Docker Desktop** (Windows, Mac o Linux): https://www.docker.com/products/docker-desktop/
- **Git**, para descargar el código.
- Opcional, solo para las pruebas: Python 3.13 o superior y Node 22.

## Instalación y ejecución con Docker

1. Abra Docker Desktop.
2. Descargue el código y entre a la carpeta:
   ```
   git clone https://github.com/GabrielDelPino/frutika.git
   cd frutika
   ```
3. Configure el entorno: copie `.env.example` como `.env` y cambie `DJANGO_SECRET_KEY` por una frase larga y
   aleatoria (ver la sección Configuración).
4. Levante los servicios:
   ```
   docker compose up -d --build
   ```
   La primera vez tarda unos minutos. Crea la base, aplica las migraciones y carga los datos de demostración.
5. Cargue la base de requisitos del SAG que usa el asistente (27 fichas):
   ```
   docker compose exec web python manage.py cargar_requisitos_sag
   ```
6. Abra el panel en `http://localhost:8000/panel/` y la app de terreno en `http://localhost:8000/app/`.
7. Para probar desde un celular se necesita HTTPS. Obtenga la dirección pública del túnel (cambia cada vez que se
   reinicia):
   ```
   docker compose logs tunel
   ```
   Busque una línea como `https://palabras-al-azar.trycloudflare.com`.

Para detener: `docker compose down` (los datos se conservan). Para borrar todo y empezar de cero: `docker compose down -v`.

## Configuración

Las variables están en `.env` (no se sube al repositorio; el modelo es `.env.example`):

| Variable | Para qué sirve |
|---|---|
| `DJANGO_SECRET_KEY` | Clave secreta de Django. Obligatorio cambiarla. |
| `DJANGO_DEBUG` | `0` en uso normal; `1` solo para desarrollo. |
| `DJANGO_ALLOWED_HOSTS` | Dominios desde los que se puede abrir el sistema. |
| `DJANGO_CSRF_ORIGINS` | Orígenes permitidos para los formularios (incluye el túnel HTTPS). |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Base de datos y usuario de la aplicación (sin privilegios de superusuario, para que se aplique RLS). |
| `POSTGRES_PASSWORD` | Clave del superusuario de PostgreSQL dentro del contenedor. |

Los rangos de calidad, las tolerancias por destino, los umbrales de alerta y los usuarios se configuran después
desde el panel, con el rol de jefe de calidad (administrador).

## Ejecución sin Docker (opcional)

Con PostgreSQL 16 o superior instalado:

```
psql -U postgres -f db/init.sql                  # crea el rol y la base de la aplicación
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py cargar_demo
python manage.py cargar_requisitos_sag
python manage.py runserver                       # para desarrollo, defina antes DJANGO_DEBUG=1
```

## Usuarios de demostración

`cargar_demo` crea dos packings de ejemplo con un usuario por rol. La clave de todos es la de demostración definida
en `core/management/commands/cargar_demo.py` (constante `CLAVE`); úsela solo en pruebas y cámbiela en cualquier
instalación con datos reales.

| Usuario | Rol | Dónde |
|---|---|---|
| `recepcion` | Recepcionista (registra la llegada del lote: guía, peso, bins, cuartel) | App de terreno |
| `operario1`, `operario2` | Operario de control de calidad | App de terreno |
| `supervisor` | Supervisor (consulta, corrige con motivo, revisa alertas, usa el asistente) | Panel y app |
| `gerente` | Gerente (resumen y consultas) | Panel |
| `admin` | Jefe de calidad (administrador: rangos, umbrales y usuarios) | Panel |
| `recepcion_b`, `operario1_b`, `supervisor_b`, … | Mismos roles en un segundo packing | Para probar el aislamiento |

Los rangos, tolerancias por mercado y el catálogo de defectos son **valores de ejemplo** (basados en la pantalla
de calidad del packing visitado), por validar con el asesor agronómico.

## Uso básico

1. **Recepción** (`/app/`, recepcionista): registra el lote que llega; queda pendiente de inspección.
2. **Inspección** (`/app/`, operario): elige el lote y el destino, ingresa la muestra y los defectos en gramos y,
   si quiere, toma una foto para la sugerencia de madurez. La app calcula el resultado (aprobado u objetado) y
   guarda en la tablet aunque no haya red; al volver la conexión sincroniza.
3. **Revisión** (`/panel/`, supervisor): inspecciones, detalle, corrección con motivo e historial de versiones,
   alertas por lote, lotes, trazabilidad con exportación CSV y asistente.
4. **Resumen** (`/panel/`, gerente) y **configuración** (`/panel/`, jefe de calidad: rangos, umbrales y usuarios).

El manual de usuario completo, con capturas por rol, está en [`docs/Frutika_Manual_de_usuario.pdf`](docs/Frutika_Manual_de_usuario.pdf).

## Pruebas en los celulares

**Almacenamiento persistente (`/prueba/`)**: abra `https://…trycloudflare.com/prueba/`, instálela como app y siga
los pasos de la pantalla (modo avión, guardar 60 registros, cerrar, reiniciar, verificar). Capture la pantalla y
pulse “Copiar resultado”.

**Sincronización con dos dispositivos (`/app/`)**: ingrese en cada celular con un operario distinto, active el
modo avión, registre inspecciones, desactive el modo avión y compruebe en el panel que llegaron todas una sola vez.
En la app, “Diagnóstico y conciliación” › “Conciliar con el servidor” muestra si falta o se duplicó algún registro.

## Pruebas automáticas

```
docker compose exec web python -m pytest          # reglas, aislamiento, permisos y sincronización
node pruebas/js/reglas.test.mjs                   # reglas de la tablet (requiere Node 22)
python pruebas/e2e/flujo_sin_conexion.py http://localhost:8000   # recorrido con Playwright
```

Pruebas de capacidad y continuidad (se ejecutan a mano, no en la integración continua):

```
python manage.py poblar_volumen                   # carga unas 32.000 inspecciones de ejemplo
pip install locust==2.47.0
locust -f pruebas/carga/locustfile.py --headless -u 13 -r 3 -t 300s --host http://localhost:8000 --csv carga
python pruebas/restauracion/prueba_restauracion.py http://localhost:8000   # respaldo, borrado, restauración y reenvío
```

La prueba de restauración usa `pg_dump`, `dropdb` y `pg_restore` locales; con Docker se cambian los comandos con las
variables `CMD_RESPALDO`, `CMD_BORRAR`, `CMD_RESTAURAR`, `CMD_DETENER` y `CMD_INICIAR` (ver el inicio del archivo).
Los resultados del 22-11-2026 están en `pruebas/evidencias/carga/` y `pruebas/evidencias/restauracion_*.json`.

Pruebas del 27-11-2026 (Anexo E del informe, PR-03b, PR-11b, PR-12b, PR-12c y PR-23 a PR-27):

```
sudo pruebas/carga/entorno_azure.sh iniciar           # PostgreSQL 18.6 y Python 3.14 con los límites de Azure B1 y B1ms (Linux, cgroups v1)
sudo pruebas/carga/correr_azure.sh                    # carga en ese entorno: uso esperado, base sin créditos y estrés
python pruebas/carga/prueba_tablets_y_panel.py http://127.0.0.1:8000           # 3 tablets a la vez y carga completa del panel
python pruebas/sincronizacion/prueba_turno_red_limitada.py http://127.0.0.1:8000 --reps 5   # turno de 60 con foto a 5 Mbps
python pruebas/sincronizacion/prueba_corte_escritura.py http://127.0.0.1:8000  # cortes durante la escritura
python pruebas/e2e/requisitos_app.py http://127.0.0.1:8000                     # catálogo, foto de 1.280 px y edición durante el envío
python pruebas/e2e/accesibilidad.py http://127.0.0.1:8000                      # WCAG 2.2 AA con axe-core
```

Los resultados están en `pruebas/evidencias/carga_azure/`, `pruebas/evidencias/sincronizacion/` y en los JSON
`requisitos_app_*` y `accesibilidad_*` de `pruebas/evidencias/`. Con PostgreSQL 18.6 y Python 3.14, en esa fecha
pasaban las 37 pruebas de pytest.

La integración continua (`.github/workflows/ci.yml`) corre lo mismo en cada push a `main`, con PostgreSQL real
para probar RLS, y busca secretos con gitleaks. Dependabot revisa dependencias cada semana.

## Desarrollo guiado por especificaciones

La carpeta `specs/` tiene, por módulo, la especificación, el plan, las tareas y la validación con la evidencia
ejecutada (kit SDD de la asignatura).
