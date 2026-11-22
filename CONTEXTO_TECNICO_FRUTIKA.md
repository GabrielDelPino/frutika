# Contexto técnico real de Frutika

Reemplaza a `CONTEXTO_TECNICO_EJEMPLO.md` del kit (que suponía Django con Tailwind y un paquete `core` de configuración).

| Tema | En Frutika |
|---|---|
| Lenguaje y framework | Python 3.14 (imagen Docker), Django 5.2, Django REST Framework 3.16 |
| Paquete de configuración | `frutika/` (`frutika/settings.py`, `frutika/urls.py`); no hay `test_settings` separado |
| Apps | `core` (cliente, usuario y rol, RLS), `calidad` (modelo, reglas, sincronización, alertas), `api`, `panel`, `asistente` |
| Base de datos | PostgreSQL 18 con seguridad por filas (migración `calidad/0003_rls.py`); rol de aplicación `frutika`, no superusuario |
| Autenticación | Sesión de Django en el panel; token de DRF en la app de terreno |
| Roles | operario, supervisor, gerente, administrador (`Usuario.puede()`) |
| Aplicación de terreno | PWA en `pwa/app/` (JavaScript sin compilación, IndexedDB, service worker), servida en `/app/` |
| Estilos | CSS propio en `pwa/app/estilos.css` y en `panel/templates/panel/base.html`; sin Tailwind |
| Pruebas | `python -m pytest` (carpeta `pruebas/`, requiere PostgreSQL), `node pruebas/js/reglas.test.mjs`, Playwright en `pruebas/e2e/` |
| Ejecución | `docker compose up -d --build` (base, web y túnel HTTPS de Cloudflare) |
| Integración continua | `.github/workflows/ci.yml` (pytest con PostgreSQL, node, gitleaks) y Dependabot |
| Secretos | Variables en `.env` (no se versiona); ejemplo en `.env.example` |
