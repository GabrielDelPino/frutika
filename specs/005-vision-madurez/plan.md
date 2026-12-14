# 005 — Plan técnico: sugerencia de madurez por foto

Estado: **implementado** (ver validation.md). Fecha: 10-12-2026. Implementación autorizada: **SÍ**, T-005-01 a T-005-08 (Gabriel Del Pino, 10-12-2026).
Spec: `specs/005-vision-madurez/spec.md`. Evidencia del modelo: `pruebas/vision/Frutika_deteccion_vision.ipynb` y `pruebas/vision/deteccion/`.

## Resumen

El detector `frutika-det-v1` (YOLOv8n, ONNX de 12,2 MB, entrada 640 × 640, salida 1 × 7 × 8.400) se ejecuta en la PWA con **ONNX Runtime Web 1.31.1** (WebAssembly, un hilo), dentro de un *Web Worker* para no bloquear la pantalla. La preparación de la foto y la decodificación (filtro por confianza, NMS por clase y vuelta a la escala de la foto) se programan en JavaScript igual que en el paso 8 del cuaderno, donde ese procedimiento coincidió en 100 % con Ultralytics. El servidor no ejecuta el modelo: solo recibe y guarda el registro de la sugerencia junto con la inspección.

## Archivos (reales; los nuevos se marcan como propuesta)

| Archivo | Cambio |
|---|---|
| `pwa/app/vision.js` *(nuevo, propuesta)* | Orquesta la sugerencia: prepara la foto (letterbox 640 con gris 114 en un `OffscreenCanvas` o `canvas`), la envía al worker, decodifica, aplica piso 0,25 y umbral 0,725 solo para maduro, cuenta por clase y estima los gramos de C01 y C02. Exporta funciones puras para probarlas en Node. |
| `pwa/app/vision.worker.js` *(nuevo, propuesta)* | Carga `ort.wasm.min.js` y el modelo una sola vez y ejecuta `session.run`. Devuelve la salida y los milisegundos. |
| `pwa/app/vendor/ort/` *(nuevo, propuesta)* | Copia local de ONNX Runtime Web 1.31.1 (`ort.wasm.min.js` y `ort-wasm-simd*.wasm`), sin CDN, para que funcione sin red. Licencia MIT. |
| `pwa/app/modelo/frutika-det-v1.onnx` y `.json` *(nuevos, propuesta)* | Modelo y ficha del cuaderno (SHA-256 verificado). |
| `pwa/app/index.html` | Botón **Sugerir madurez** junto a la foto, lienzo con los recuadros, resumen y botones **Usar sugerencia** e **Ignorar**. |
| `pwa/app/app.js` | Llama a `vision.js`; descarta la sugerencia si cambia la foto (RF-005-11) y devuelve C01 y C02 a sus valores previos si ya se había usado y luego se ignora o cambia la foto (RF-005-12); al guardar agrega `sugerencia_vision` a la inspección con la decisión calculada (aceptada si los gramos finales son iguales a los sugeridos, corregida si difieren, ignorada si no se pulsó **Usar sugerencia**). |
| `pwa/app/estilos.css` | Estilos del resumen y de los recuadros, con texto además del color. |
| `pwa/app/sync.js` | `cuerpo()` agrega `sugerencia_vision` cuando existe. |
| `pwa/app/sw.js` | Versión `frutika-app-v13`; agrega el modelo, el worker y ONNX Runtime a `ARCHIVOS`. |
| `calidad/models.py` | Nuevo modelo `SugerenciaVision(DelCliente)`, uno a uno con `Inspeccion`. |
| `calidad/migrations/0007_sugerencia_vision.py` *(nuevo)* | Crea la tabla y su política RLS por cliente, con el mismo patrón que las tablas existentes. |
| `calidad/sync.py` | `procesar_registro` guarda o actualiza la sugerencia por `inspeccion_id` (idempotente). Valida tipos y rangos; si la sugerencia es inválida, se descarta y la inspección se guarda igual. |
| `panel/views.py` y `panel/templates/panel/detalle.html` | Bloque «Sugerencia de madurez»: sugerido frente a confirmado, decisión, versión del modelo, umbral y milisegundos. |
| `pruebas/test_vision.py` *(nuevo)* | Pruebas del servidor. |
| `pruebas/js/vision.test.mjs` *(nuevo)* | Pruebas de la decodificación y del conteo con una salida real guardada del modelo. |
| `pruebas/e2e/vision_sin_conexion.py` *(nuevo)* | Flujo completo en Chromium sin red. |
| `pruebas/vision/` | Cuaderno ejecutado y carpeta `deteccion/` (sin `.pt`), como evidencia. |

## Datos

`SugerenciaVision`: `inspeccion` (uno a uno, clave primaria), `cliente` (para RLS), `version_modelo` (texto), `piso` y `umbral` (decimales), `n_maduro`, `n_rojo`, `n_verde`, `n_revisar` (enteros ≥ 0), `c01_sugerido_g`, `c02_sugerido_g`, `c01_final_g`, `c02_final_g` (decimales ≥ 0), `decision` (`aceptada`, `corregida` o `ignorada`), `ms` (entero), `creada_en`.

No se guardan los recuadros ni otra foto. La migración solo agrega una tabla, así que las inspecciones existentes no cambian. Reversión: revertir la migración 0007 y los archivos de la app; las tablets con la versión anterior siguen sincronizando, porque el campo es opcional.

## Decisiones técnicas

- **Un hilo de WebAssembly, sin WebGPU por ahora.** Con varios hilos, el sitio necesita los encabezados COOP y COEP (aislamiento entre orígenes), que pueden afectar al resto de la app. WebGPU queda como mejora si el iPhone no cumple la meta de 3 s (DP-005-03).
- **El modelo va en el *precache*.** Así, después de instalar con red, la sugerencia funciona sin red (RF-005-09). Son unos 22 MB extra, dentro de la cuota del almacenamiento persistente que ya se probó en iPhone y Android.
- **Umbral y piso en la ficha JSON** del modelo, para que la versión y el umbral queden registrados juntos y se puedan cambiar con una versión nueva sin tocar el código.
- **La sugerencia usa la foto antes de comprimirla** (la app la reduce a 1.280 px para enviarla). Si no está disponible, usa la comprimida, que sigue siendo mayor que 640 px.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| El iPhone tarda más de 3 s | Medir en el dispositivo (T-005-09). Opciones: entrada de 480 px o WebGPU. Se informa el tiempo real. |
| Memoria en teléfonos de gama baja | Cargar el modelo solo al pedir la primera sugerencia y liberar la sesión al salir del formulario. Si falla, el formulario sigue funcionando a mano (RF-005-08). |
| La reducción de la foto del navegador da resultados un poco distintos | Ya medido: 97 % de coincidencia, y el mismo error grave en el ensayo (procedimiento de la app 0,7 % con umbral 0,725). |
| Licencia AGPL-3.0 | Declarada en la ficha, el README y la defensa; prototipo académico. Antes de vender: licencia Enterprise o MobileNetV3. |
| Fotos distintas a las del ensayo (muestra en una capa, otra luz) | La persona confirma siempre. Validación en packing como trabajo futuro. |

## Pruebas

- **Servidor (pytest):** guardar una sugerencia; reenvío idempotente (un solo registro); RLS (otro cliente no la ve); sugerencia inválida descartada sin rechazar la inspección; el resultado objetado o aprobado usa los valores confirmados (RF-005-06).
- **JavaScript (Node):** con una salida real del modelo guardada como fixture desde el cuaderno, la decodificación entrega las mismas cajas que Python; conteo con umbral; estimación de gramos.
- **E2E (Playwright, Chromium):** en modo sin red, foto de una bandeja propia → sugerencia visible sin solicitudes de red → **Usar sugerencia** → guardar → sincronizar al volver la red → el panel muestra sugerido frente a confirmado. Más los casos de foto cambiada (RF-005-11) y modelo que no carga (RF-005-08).
- **Regresión:** pytest completo, `flujo_sin_conexion.py`, `resumen_destino.py` y axe-core AA en la app con el bloque nuevo.
- **Dispositivo real (manual, Gabriel):** iPhone en modo avión, 10 fotos; se anotan los milisegundos que muestra la app y si la pantalla responde mientras procesa.
