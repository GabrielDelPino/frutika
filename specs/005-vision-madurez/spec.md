# 005 — Sugerencia de madurez por foto en el dispositivo

Estado: **implementado y verificado en entorno de pruebas** (T-005-01 a T-005-08); pendiente la medición en iPhone (T-005-09) y la aceptación del equipo. Fecha: 10-12-2026.
Módulo: aplicación de terreno (PWA) y panel. Fuente: paquete 7.5 del informe de desarrollo (mejora futura), recomendación del profesor en clase (9-12-2026: «pasar el modelo a ONNX y ejecutarlo en el dispositivo, no en el servidor») y sus comentarios escritos del 5-12-2026 sobre el ensayo de visión.
Implementación autorizada: **SÍ**, T-005-01 a T-005-08 (Gabriel Del Pino, 10-12-2026). Revisión del equipo: pendiente.

## Problema y resultado

Hoy la persona de calidad cuenta a ojo los arándanos rojos y verdes de la muestra y anota sus gramos (defectos C01 «Bayas rojas» y C02 «Bayas verdes»). Es lento y depende de quién mira.

Resultado esperado: al tomar la foto de la muestra, la aplicación **sugiere** cuántos frutos ve maduros, rojos y verdes, **sin conexión y sin enviar la foto a ningún servidor**. La persona confirma o corrige, y lo que se guarda y sincroniza es el **valor confirmado**, junto con la sugerencia, la versión del modelo y la decisión humana. La IA nunca decide sola.

Se reconoce como resuelto cuando, en un teléfono o tablet sin red, una foto de la muestra produce la sugerencia en pocos segundos, se puede aceptar o corregir, y el panel muestra lo sugerido frente a lo confirmado.

## Actores y permisos

| Acción / datos | Anónimo | Operario | Supervisor | Gerente | Administrador |
|---|---|---|---|---|---|
| Pedir sugerencia en la app de terreno | No | Sí | Sí | No (no usa la app) | No (no usa la app) |
| Aceptar, corregir o ignorar la sugerencia | No | Sí | Sí | No | No |
| Ver sugerencia frente a confirmado en el panel | No | No | Sí | Sí | Sí |
| Corregir después en el panel (flujo de corrección existente, 003) | No | No | Sí | No | No |
| Cambiar el umbral o el modelo | No | No | No | No | No (se cambia con una versión nueva de la app; ver DP-005-02) |

Se reutilizan los permisos existentes: `registrar` = {operario, supervisor}; `consultar` = {supervisor, gerente, administrador}; `corregir` = {supervisor}. Cada cliente ve solo sus datos (RLS, spec 003).

## Alcance y exclusiones

**Incluye**
- Detección y clasificación de madurez (maduro, rojo, verde) de cada fruto en **la foto completa** de la muestra, en el dispositivo, con ONNX Runtime Web.
- Política de umbral: los frutos sugeridos como *maduro* con confianza baja quedan como **revisar** (no cuentan como maduros).
- Flujo **sugerir → confirmar o corregir → sincronizar el valor confirmado**.
- Registro de auditoría por inspección: versión del modelo, umbral, conteos sugeridos, decisión y valores finales.
- Medición en el dispositivo del tiempo desde la foto hasta la sugerencia.
- Vista en el panel de lo sugerido frente a lo confirmado.

**No incluye (trabajo futuro)**
- Calibre (exige una referencia dimensional en la foto), defectos distintos de rojo y verde (pedicelo, russet, heridas, etc.), firmeza y grados Brix (no se pueden afirmar desde una foto RGB; entrevista con la especialista).
- Validación del modelo en un packing real con una persona de calidad etiquetando (pendiente para la puesta en marcha).
- Reentrenamiento con fotos de clientes, envío de fotos al servidor para análisis y procesamiento en Azure.
- Licencia comercial del modelo (AGPL-3.0 de Ultralytics): se revisa antes de vender el servicio; alternativa sin esa restricción: MobileNetV3.

## Historias y flujo

**HU-005-1.** Como operario, quiero que la app me sugiera cuántos arándanos rojos y verdes hay en la foto de la muestra, para registrar más rápido y con un criterio parejo.

**HU-005-2.** Como supervisor, quiero ver qué sugirió la app y qué confirmó la persona, para auditar el uso de la IA y detectar si el modelo se equivoca.

Flujo principal (app de terreno, con o sin red):
1. El operario abre una inspección nueva y toma o adjunta la foto de la muestra (campo existente).
2. Pulsa **Sugerir madurez**. La app procesa la foto en el dispositivo y muestra la foto con recuadros de color y un resumen: *N maduros, N rojos, N verdes, N revisar* y los porcentajes.
3. Elige una opción:
   - **Usar sugerencia**: la app rellena los gramos estimados de C01 y C02 (ver DP-005-01); los campos quedan editables.
   - **Corregir**: edita los valores antes de guardar.
   - **Ignorar**: registra a mano, como hoy.
4. Guarda la inspección. Las reglas de aprobado u objetado se calculan con los **valores confirmados**, nunca con la sugerencia.
5. Al sincronizar, el registro de la sugerencia viaja con la inspección en la misma cola (idempotente, spec 002).

Errores y casos borde:
- La foto no tiene frutos detectados → mensaje «No se reconocieron arándanos; registre a mano».
- El dispositivo no puede cargar el modelo (memoria, navegador antiguo) → aviso y formulario manual normal.
- El modelo aún no está en el dispositivo (primer uso sin haberse descargado) → aviso «La sugerencia estará disponible tras la próxima conexión».
- El operario cambia la foto después de pedir la sugerencia → la sugerencia anterior se descarta.

## Requisitos funcionales

- **RF-005-01:** CUANDO el operario pide la sugerencia sobre la foto de la muestra, EL SISTEMA ejecuta el modelo en el dispositivo, sin conexión y sin enviar la foto, y muestra los recuadros y el conteo y porcentaje de maduros, rojos, verdes y *revisar*.
- **RF-005-02:** SI un fruto sugerido como *maduro* tiene confianza menor que el umbral de revisión, ENTONCES EL SISTEMA lo muestra como *revisar* y no lo cuenta como maduro.
- **RF-005-03:** SI un fruto detectado tiene confianza menor que el piso de detección, ENTONCES EL SISTEMA no lo cuenta.
- **RF-005-04:** CUANDO el operario elige **Usar sugerencia**, EL SISTEMA rellena los campos de C01 y C02 con los valores estimados, y estos siguen editables (DP-005-01).
- **RF-005-05:** CUANDO se guarda la inspección, EL SISTEMA registra con ella: versión del modelo, umbral y piso aplicados, conteos sugeridos por clase, decisión (*aceptada*, *corregida* o *ignorada*), valores finales de C01 y C02 y tiempo de la sugerencia en milisegundos.
- **RF-005-06:** EL SISTEMA calcula el resultado aprobado u objetado y las alertas solo con los valores confirmados; la sugerencia nunca los cambia por sí sola.
- **RF-005-07:** CUANDO la inspección se sincroniza, EL SISTEMA envía el registro de la sugerencia en la misma operación idempotente; reenviarla no duplica nada.
- **RF-005-08:** SI el modelo no se puede cargar o ejecutar, ENTONCES EL SISTEMA muestra un aviso y el registro manual funciona igual que antes.
- **RF-005-09:** CUANDO la app se instala o actualiza con conexión, EL SISTEMA guarda el modelo en el dispositivo para usarlo después sin red.
- **RF-005-10:** CUANDO un supervisor, gerente o administrador abre el detalle de una inspección en el panel, EL SISTEMA muestra lo sugerido frente a lo confirmado, la decisión y la versión del modelo.
- **RF-005-11:** SI la foto cambia después de pedir la sugerencia, ENTONCES EL SISTEMA descarta la sugerencia anterior.
- **RF-005-12:** SI la persona había pulsado **Usar sugerencia** y luego pulsa **Ignorar** o cambia la foto, ENTONCES EL SISTEMA devuelve bayas rojas y bayas verdes a los valores que tenían antes de usarla y avisa. (Detectado en la prueba del iPhone del 12-12-2026: los gramos de la foto anterior quedaban en el formulario.)

## Datos y reglas

- **Clases**: maduro, rojo y verde, según la *Norma de Calidad y Condición del Arándano fresco de exportación* (Comité de Arándanos de Chile, 2019): rojo si más de 20 % de la superficie es roja; verde si más de 10 % es verde.
- **Modelo**: `frutika-det-v1` (YOLOv8n de detección, entrada 640 × 640, unos 12 MB en ONNX), con una ficha JSON: versión, clases, umbral sugerido y huella SHA-256. Origen y métricas: ensayo `pruebas/vision/Frutika_deteccion_vision.ipynb`.
- **Piso de detección**: 0,25 (valor por defecto de Ultralytics; bajo él, la detección no se cuenta como fruto).
- **Umbral de revisión para maduro**: **0,725**. Partió de 0,80, el valor que el equipo ya fijó en la prueba PR-21 del informe («las sugerencias bajo 80 % pasan a revisión»), y se ajustó con los resultados del ensayo de detección (DP-005-02).
- **Tolerancias de referencia** (Norma del Comité de Arándanos, 2019, tabla de defectos del informe): fruta inmadura **verde 2 %** (defecto mayor) y fruta inmadura **roja 10 %** (defecto menor). Son las que el error del modelo no debe poder alterar.
- **Estimación de gramos** (DP-005-01): gramos de C01 = (rojos / frutos contados, incluidos los *revisar*) × peso de la muestra; igual para C02 con los verdes. Supone frutos de peso parecido; por eso es una sugerencia editable.
- **Registro de la sugerencia**, uno por inspección: versión del modelo, piso, umbral, conteos (maduro, rojo, verde, revisar), decisión, C01 y C02 sugeridos y finales, milisegundos, fecha. No se guardan los recuadros ni una foto adicional: la foto ya se guarda con la inspección (spec 001).
- **Conservación y auditoría**: igual que la inspección. Una corrección en el panel (spec 003) conserva la versión anterior y no borra el registro de la sugerencia.

## Criterios de aceptación

| RF | Dado / cuando | Entonces |
|---|---|---|
| 01, 09 | Teléfono en modo avión, app instalada antes con red; se toma la foto de una bandeja y se pide la sugerencia | Aparecen los recuadros y el resumen, sin solicitudes de red (comprobado en las herramientas del navegador) |
| 02 | Foto con un fruto *maduro* de confianza bajo el umbral | Se muestra en amarillo como *revisar* y no suma a maduros |
| 04, 05 | Se pulsa **Usar sugerencia**, se cambia C02 a mano y se guarda | La inspección guarda la decisión *corregida*, los valores sugeridos y los finales |
| 05 | Se pide la sugerencia y se pulsa **Ignorar** | Se guarda la decisión *ignorada* y los valores escritos a mano |
| 06 | La sugerencia indica 0 verdes, pero la persona confirma C02 sobre la tolerancia | La inspección queda objetada (manda lo confirmado) |
| 07 | Se sincroniza dos veces la misma inspección con sugerencia | El servidor guarda un solo registro de sugerencia |
| 08 | Se simula que el modelo no carga | Se ve el aviso y la inspección se registra a mano sin errores |
| 10 | Supervisor abre el detalle en el panel | Ve sugerido frente a confirmado, decisión y versión; un operario no puede abrir el panel (spec 003) |
| 11 | Se pide la sugerencia y luego se cambia la foto | La sugerencia desaparece hasta pedirla de nuevo |
| Ensayo | Cuaderno ejecutado con las 49 bandejas propias (no usadas para entrenar) | Se informan exhaustividad por clase, error grave y porcentaje a revisión con el umbral elegido (no se inventan cifras) |

## No funcionales

- **Sin conexión y privacidad**: la foto no sale del dispositivo para la sugerencia.
- **Tiempo**: meta propuesta de **3 segundos o menos** desde que se pide la sugerencia hasta verla, en el iPhone de prueba. No tiene fuente externa: se razona contra la línea base del informe (unos 6 minutos por muestra), frente a la cual unos segundos no cambian el trabajo. Se mide y se informa aunque no se cumpla (DP-005-03).
- **Sin bloqueo**: la pantalla sigue respondiendo mientras procesa (ejecución fuera del hilo principal).
- **Tamaño**: el modelo no debe superar 15 MB.
- **Accesibilidad**: los colores de los recuadros llevan además texto (no solo color), contraste AA (WCAG 2.2) como el resto de la app.
- **Licencia**: AGPL-3.0 declarada en la ficha del modelo y en el README.

## Compatibilidad

- **001 (registro sin conexión)**: el formulario y la foto funcionan igual si no se usa la sugerencia.
- **002 (sincronización)**: se agrega un dato opcional al envío; las tablets con la versión anterior siguen sincronizando sin él.
- **003 (panel y aislamiento)**: el registro de la sugerencia queda bajo RLS por cliente; la corrección del supervisor sigue igual.
- **004 (asistente)**: sin cambios.
- **Service worker**: sube de versión para guardar el modelo; las tablets deben recargar una vez.

## Supuestos y decisiones pendientes

Supuestos reversibles:
- La sugerencia se calcula sobre la misma foto de la muestra que ya existe en el formulario.
- La muestra se fotografía desde arriba y con buena luz. Las bandejas del ensayo eran de cosecha y con fruta amontonada, más difíciles que una muestra en una sola capa.

Decisiones para el equipo:
- **DP-005-01**: ¿la sugerencia **rellena** C01 y C02 al pulsar *Usar sugerencia* (propuesta) o **solo se muestra** al lado y la persona escribe los gramos?
- **DP-005-02** *(cerrada con datos, 10-12-2026)*: criterio: **el error del modelo no debe poder cambiar el resultado de una muestra que está justo en la tolerancia**. Con la tolerancia de verdes de 2 %, si el modelo deja pasar como maduros un 2 % de los verdes, una muestra con 2,00 % de verdes se mediría con 1,96 %, y la decisión no cambia. Meta: **error grave ≤ 2 %** (verdes o rojos aceptados como maduros). Resultado del ensayo (`pruebas/vision/Frutika_deteccion_vision.ipynb`, 737 frutos de 49 bandejas nunca vistas): con el umbral inicial de 0,80 (PR-21), el error grave es 0,2 %, pero un 32 % de los frutos va a revisión y solo un 16 % de los maduros se acepta. Con **0,725**, la meta se cumple en **todos** los subconjuntos revisados: total 0,9 %, sin las bandejas con fotos casi iguales 1,1 %, sesión del 20-nov 0,7 %, sesión del 23-nov 1,5 %, procedimiento de la app 0,7 % y prueba pública 0 %. En ese caso un 22,7 % de los frutos va a revisión. Con 0,65 el total cumple (1,8 %), pero la sesión del 23-nov no (2,2 %). **Decisión: umbral 0,725.** Las diferencias entre umbrales son de pocos frutos (la sesión del 23-nov tiene 136 inmaduros: 2,2 % = 3 frutos), por lo que el umbral se revisará con datos del piloto.
- **DP-005-03**: meta de tiempo en el dispositivo (propuesta: 3 s) y qué hacer si el iPhone o la tablet no la cumplen (por ejemplo, entrada de 480 px).
- **DP-005-04**: ¿se muestra el porcentaje de confianza al operario? Propuesta: no; solo el color y la etiqueta *revisar*.

## Revisión y cambios

- 10-12-2026: borrador inicial (Claude), a revisar por Gabriel Del Pino y Alan Rifo. Pendiente: resultados del ensayo de detección para cerrar DP-005-02.
- 10-12-2026: se anclan el umbral (0,80, PR-21 del informe) y la meta de error grave (tolerancia de verdes 2 % de la Norma). Gabriel delega la elección de las propuestas en lo que mejor asegure el funcionamiento: se adoptan DP-005-01 (rellenar y dejar editable), DP-005-03 (3 s, a medir) y DP-005-04 (sin porcentaje de confianza) como propuestas del equipo, a confirmar en la revisión.
- 10-12-2026: ensayo de detección ejecutado en Colab (GPU T4, 14,8 min). Resultados en `pruebas/vision/deteccion/`. Se cierra DP-005-02 con umbral 0,725.
