# Frutika · Prototipo

Control de calidad de arándano en packing: registro en tablet **sin conexión**, sincronización sin pérdidas ni
duplicados, panel web con trazabilidad y aislamiento entre clientes. Proyecto de título TIHI84, INACAP
(Gabriel Del Pino y Alan Rifo).

| Parte | Tecnología | Dirección |
|---|---|---|
| App de terreno (PWA) | HTML, CSS y JavaScript; IndexedDB y service worker | `/app/` |
| Prueba de almacenamiento persistente | Página independiente | `/prueba/` |
| Panel web | Django 5.2 (plantillas) | `/panel/` |
| API | Django REST Framework 3.16 | `/api/` |
| Base de datos | PostgreSQL 18 con seguridad por filas (RLS) | — |

## Levantarlo en un notebook (Windows, Mac o Linux)

1. Instale **Docker Desktop** (https://www.docker.com/products/docker-desktop/) y ábralo.
2. Descargue el código: `git clone <url-del-repositorio>` y entre a la carpeta `frutika`.
3. Copie `.env.example` como `.env` y cambie `DJANGO_SECRET_KEY` por una frase larga.
4. Ejecute:
   ```
   docker compose up -d --build
   ```
   La primera vez tarda unos minutos. Crea la base, aplica las migraciones y carga datos de demostración.
5. Obtenga la dirección HTTPS pública (cambia cada vez que se reinicia el túnel):
   ```
   docker compose logs tunel
   ```
   Busque una línea como `https://palabras-al-azar.trycloudflare.com`.
6. En el notebook también funciona `http://localhost:8000/panel/`.

Para detener: `docker compose down` (los datos se conservan). Para borrar todo y empezar de cero: `docker compose down -v`.

## Usuarios de demostración (clave `frutika2026`)

| Usuario | Rol | Dónde |
|---|---|---|
| `recepcion` | Recepcionista (registra la llegada del lote: guía, peso, bins, cuartel) | App de terreno |
| `operario1`, `operario2` | Operario | App de terreno |
| `supervisor` | Supervisor (consulta, corrige, revisa alertas) | Panel y app |
| `gerente` | Gerente (consulta) | Panel |
| `admin` | Jefe de calidad (administrador) (rangos) | Panel |
| `operario1_b`, `supervisor_b`, … | Mismos roles en un segundo cliente | Para probar el aislamiento |

Los rangos, tolerancias por mercado y el catálogo de defectos son **valores de ejemplo** (basados en la pantalla
de calidad del packing visitado), por validar con el asesor agronómico.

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
`requisitos_app_*` y `accesibilidad_*` de `pruebas/evidencias/`. Con PostgreSQL 18.6 y Python 3.14 pasan las 37
pruebas de pytest.

La integración continua (`.github/workflows/ci.yml`) corre lo mismo en cada push a `main`, con PostgreSQL real
para probar RLS, y busca secretos con gitleaks. Dependabot revisa dependencias cada semana.

## Desarrollo guiado por especificaciones

La carpeta `specs/` tiene, por módulo, la especificación, el plan, las tareas y la validación con la evidencia
ejecutada (kit SDD de la asignatura).
