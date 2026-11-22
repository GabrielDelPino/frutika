# 002 · Plan

- Cliente: `pwa/app/sync.js`. Cada registro lleva `rev` (contador local) y `campos_ts` (hora de edición de cada campo).
- Servidor: `POST /api/sync/` → `calidad/sync.py`. Cada registro se procesa en su propia transacción (savepoint) y con `select_for_update`.
- Idempotencia por id generado en la tablet (clave primaria). Fusión por campo comparando `campos_ts`.
- `GET /api/conciliacion/` devuelve id, versión y valores para comparar con la copia local (botón “Conciliar” en la app).
- Fotos por `POST /api/fotos/`, idempotentes por id; si la inspección aún no llega, responde 409 y se reintenta.
