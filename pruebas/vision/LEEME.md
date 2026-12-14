# Ensayo de modelos de visión (PR-20, Anexo F del informe)

Prueba de clasificación de madurez del arándano (maduro, rojo, verde) con ocho modelos,
ejecutada el 24-11-2026 en Google Colab con GPU Tesla T4. No es código del producto: la
integración del modelo en la aplicación quedó fuera del alcance (paquete 7.5).

| Archivo | Qué es |
|---|---|
| `Frutika_ensayo_vision.ipynb` | Notebook ejecutado: código, explicación y salidas de cada paso. |
| `resultados/entorno.json` | Versiones usadas (Python, PyTorch, torchvision, Ultralytics, ONNX Runtime) y GPU. |
| `resultados/conteo_recortes.csv` | Recortes por origen, partición y clase (Tabla F1). |
| `resultados/metricas_por_modelo.csv` | Precisión, exhaustividad y F1 por clase y modelo. |
| `resultados/resumen_modelos.csv` | F1 macro, tamaño y latencia de cada modelo (Tabla 13 y F3). |
| `resultados/prueba_tamano_imagen.csv` | Prueba de tamaño de imagen: 64, 128 y 224 píxeles (Tabla F5). |
| `resultados/historial_entrenamiento.csv` | Pérdida y exactitud por época. |
| `resultados/*.png` | Muestra de recortes, matrices de confusión, curvas y calidad frente a costo (Figuras F1 a F4). |
| `resultados/predicciones_yolov8n.png` | Paso 8 (27-11-2026): predicciones del modelo elegido en la prueba de packing (Figura F6). |

Resultado: se eligió YOLOv8n-cls (F1 macro 0,968 en la prueba de packing y 0,929 en la pública,
5,5 MB, 2,3 ms por imagen en CPU).

Datos: el conjunto público de Roboflow Universe y las fotos propias del packing etiquetadas en
el proyecto privado de Roboflow «Frutika madurez arandanos» no se suben al repositorio. Los
modelos exportados a ONNX (unos 160 MB) se guardan fuera del repositorio por su tamaño; se
vuelven a generar ejecutando el notebook.

## Ensayo de detección (spec 005, 10-12-2026)

Detector de madurez sobre la **foto completa** (YOLOv8n de detección), en respuesta a los comentarios del profesor del
5-12-2026. Entrenado solo con las 706 fotos originales del conjunto público; probado con las 149 fotos propias de
49 bandejas (737 frutos etiquetados), que no se usaron para entrenar ni para elegir el modelo. Ejecutado el 10-12-2026
en Google Colab con GPU Tesla T4 (14,8 min).

| Archivo | Qué es |
|---|---|
| `Frutika_deteccion_vision.ipynb` | Cuaderno del ensayo (la copia ejecutada, con salidas, está en Drive `Frutika_vision`). |
| `deteccion/resumen.json` | Resultados principales. |
| `deteccion/tablas/` | División y clases descartadas, duplicados, matrices, umbrales, paridad ONNX y tiempos. |
| `deteccion/figuras/` | Duplicados a revisar, curvas de entrenamiento, umbral frente a revisión, matrices y ejemplos. |
| `deteccion/modelo/` | Ficha del modelo. El `.onnx` está en `pwa/app/modelo/` (lo usa la app); el `.pt` queda fuera del repositorio. |

Resultado: 93 % de los frutos etiquetados encontrados en las bandejas propias; con el umbral 0,725 (política «solo
maduro»), 0,9 % de verdes o rojos aceptados como maduros y 22,7 % de frutos a revisión. Prueba pública: mAP50 0,774.
Decisión del umbral en `specs/005-vision-madurez/spec.md` (DP-005-02). Modelo con licencia AGPL-3.0 (Ultralytics).
