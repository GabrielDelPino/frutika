# 001 · Plan

- Aplicación web progresiva en `pwa/app/` (HTML, CSS y JavaScript sin compilación), servida en `/app/`.
- Service worker (`sw.js`) guarda la aplicación para abrir sin red; la API nunca se guarda en caché.
- IndexedDB (`db.js`): almacenes `config`, `inspecciones` (índice por estado) y `fotos`. La inspección y su foto se escriben en una sola transacción.
- Reglas (`reglas.js`) con la misma lógica que `calidad/reglas.py`; el servidor recalcula y manda.
- Al ingresar se pide `navigator.storage.persist()` para que el navegador no borre los datos.
- Riesgo principal: que el navegador desaloje IndexedDB. Prueba temprana en dispositivo real (`/prueba/`); si falla, alternativa Flutter (sección 2.1.1 del informe).
