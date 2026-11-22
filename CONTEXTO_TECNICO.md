# Contexto técnico real de Frutika

Reemplaza a `CONTEXTO_TECNICO_EJEMPLO.md` del kit. Comprobado en el repositorio el 22-11-2026.

| Aspecto | Real en Frutika | Diferencia con el ejemplo del kit |
|---|---|---|
| Lenguaje y framework | Python 3.14 (imagen Docker) / 3.13 (entorno de pruebas de Claude); Django 5.2 LTS; Django REST Framework 3.16 | Igual base Django; se agrega DRF para la API |
| Paquete principal | `frutika/` (settings, urls, wsgi, servidor de la PWA) | El kit supone `core/`; aquí `core/` es la app de clientes y usuarios |
| Settings | Un solo `frutika/settings.py` que lee variables de entorno (`.env`) | No hay `common_settings` ni `test_settings`: las pruebas usan la base temporal que crea pytest-django (`test_frutika`) |
| Base de datos | PostgreSQL 18 (Docker); pruebas locales en PostgreSQL 16 | RLS de PostgreSQL para aislar clientes |
| Frontend | Plantillas de Django para el panel; PWA en HTML, CSS y JavaScript sin compilación (`pwa/app/`) | No se usa Tailwind |
| Pruebas | pytest + pytest-django (`pruebas/`), Node para reglas JS, Playwright para recorridos | El kit sugiere `manage.py test` |
| Ejecución | Docker Compose (`db`, `web` con gunicorn, `tunel` cloudflared) | — |
