# Plan técnico · 004 Asistente propio y requisitos del SAG

Spec: [spec.md](spec.md). Estado: propuesta; sin código.
Autorización de implementación: pendiente.

## Inspección de la base
Leídos el 2026-12-07 en la copia de trabajo del equipo:
- `asistente/views.py`, `asistente/urls.py` y `asistente/templates/asistente/asistente.html`: existen y son un marcador ("En construcción"). La vista ya usa `@con_cliente('asistente')`.
- `core/models.py`: `Usuario.puede('asistente')` ya concede supervisor, gerente y administrador, y exige cliente y usuario activo.
- `core/rls.py`: `con_cliente` fija el cliente en la sesión de base de datos y devuelve 403 sin permiso.
- `calidad/models.py`: `Mercado` (nombre, `inspeccion_sag` origen o usda, tolerancias, calibre mínimo), `Lote` (código, productor, CSG, guía; **sin región**), `Inspeccion` (`resultado`, defectos), `InspeccionDefecto`, `TipoDefecto`. Todas con `cliente_id` y RLS.
- `api/views.py` y `api/urls.py`: `Catalogo` entrega a la tablet variedades, rangos, mercados y defectos.
- `pwa/app/app.js`: el selector de destino muestra "(inspección USDA/origen)" y `infoMercado` muestra tolerancias; `pwa/app/sw.js` está en `frutika-app-v7`.
- `core/management/commands/cargar_demo.py`: destinos demo Estados Unidos, China, Corea del Sur y Europa.
- `requirements.txt`: incluye scikit-learn; no hay dependencias nuevas que agregar.
- Cambios locales: `git status` muestra archivos marcados como modificados sin diferencias de contenido (`git diff --stat`: 0 inserciones, 0 eliminaciones; probable diferencia de permisos del montaje). No se tocó ninguno.

## Diseño propuesto
Extender la app `asistente` ya existente; no se crea otra. Tres piezas:
1. **Base de requisitos** (propuesta): modelo de referencia común a todos los clientes, cargada desde un archivo de datos versionado en el repositorio con un comando de carga, de la misma forma que `cargar_demo`.
2. **Motor de consulta** (propuesta): función pura sin red que normaliza la pregunta, detecta país (alias como "EE. UU.", "USDA", "Corea") y tema (palabras clave), recupera filas y, si no hay coincidencia, prueba similitud de texto con un umbral. Bajo el umbral se abstiene. Un clasificador previo separa tres casos: requisito SAG, dato del packing (tres intenciones fijas) y rechazo.
3. **Pantalla** en `/panel/asistente/` (formulario y respuesta con fuente) y **resumen del destino** en la tablet a través del catálogo.

No se usa modelo generativo ni internet al responder (D-003). La integración reutiliza autenticación, permisos, RLS y la base de plantillas del panel; no se reconstruye nada de eso.

## Mapa por requisito
| RF | Archivos existentes / propuestos | Cambio previsto | Evidencia prevista |
|---|---|---|---|
| RF-004-01 | Existe `asistente/views.py`; propuestos `asistente/models.py`, `asistente/motor.py`, datos de requisitos | Respuesta desde la base por país y tema | Prueba de motor con las preguntas acordadas |
| RF-004-02 | Propuesto `asistente/motor.py` | Abstención con enlace al buscador | Preguntas sin ficha (Europa, tema ajeno) |
| RF-004-03 | Existe la plantilla `asistente.html` (se reemplaza el marcador) | Mostrar fuente, fecha, enlace y texto original | Prueba de plantilla y revisión visual |
| RF-004-04 | Propuesto `asistente/motor.py` | Aviso si la fecha supera un año | Prueba con fila fechada hace más de un año |
| RF-004-05 | Existen `Lote`, `Inspeccion`, `InspeccionDefecto`; propuesto `asistente/datos_packing.py` | Tres consultas bajo RLS | Prueba con dos clientes |
| RF-004-06 | Existen `puede()` y `con_cliente` | Sin cambio de código de permisos; pruebas de acceso directo | Prueba de 403 por rol |
| RF-004-07 | Propuesto `asistente/motor.py` | Clasificador de rechazo | Preguntas fuera de alcance |
| RF-004-08 | Existen `api/views.py` (`Catalogo`), `pwa/app/app.js`, `pwa/app/sw.js` | Agregar el resumen de destino al catálogo y mostrarlo; subir versión del Service Worker | E2E sin conexión en Chromium; prueba en celular |
| RF-004-09 | Propuesto modelo `ConsultaAsistente` con `cliente_id` y RLS | Registrar cada consulta | Prueba de dos consultas distintas |
| RF-004-10 | Propuesto comando de carga | Validar fuente y fecha | Prueba con fila inválida |
| RF-004-11 | Plantilla de respuesta | Texto fijo del aviso | Prueba de plantilla |

## Datos y contratos
Propuestos, no creados:
- `RequisitoSAG` (común a todos los clientes, sin `cliente_id`): país, condición, tema, texto, documento fuente, enlace, fecha de consulta, orden. Restricción: fuente y fecha obligatorias.
- `ConsultaAsistente` (por cliente, con RLS como las demás tablas): usuario, pregunta, tipo, si respondió o se abstuvo, identificadores de las filas usadas, fecha.
- Vínculo entre `Mercado` y el país de la ficha (D-006): campo opcional `pais_sag` en `Mercado`. Implica migración y compatibilidad con la tablet (el catálogo ya lo recibe).
- Archivo de datos: `asistente/datos/requisitos_sag.json` (propuesto), preparado a partir de las fichas del SAG del 2026-12-07 y revisado contra el buscador (DP-004-07).
- Contrato del catálogo: el campo de resumen por destino se agrega a cada mercado; la tablet lo guarda como el resto del catálogo.
- Validación en servidor: permisos por `con_cliente('asistente')`; la pregunta se limita en largo; el motor no ejecuta consultas construidas con el texto del usuario (consultas parametrizadas por el ORM).

## Permisos e interfaz
- Panel: matriz de la spec aplicada con `con_cliente('asistente')`; el menú ya enlaza "Asistente" para quienes lo ven.
- Tablet: el operario y el supervisor ven el resumen del destino; no hay pantalla de consulta.
- Interfaz en español claro, formulario con etiquetas, respuesta legible en móvil, navegación por teclado. Revisar con el recorrido de accesibilidad existente (`pruebas/e2e/accesibilidad.py`).

## Migraciones y reversión
Propuestas, no ejecutadas: una migración para `RequisitoSAG` y `ConsultaAsistente`, con RLS en la segunda como en la migración `calidad/0003_rls.py`; opcionalmente otra para el campo en `Mercado`. Reversión: migración inversa y eliminación del archivo de datos; la tablet sigue funcionando sin el resumen porque el campo del catálogo es opcional. Antes de aplicarlo en Azure, respaldar la base y probar la migración en una copia.

## Plan de pruebas
- Unitarias del motor: país y tema, alias, abstención, umbral, aviso de antigüedad, rechazo de acciones fuera de alcance.
- Permisos: operario, supervisor, gerente, administrador, anónimo y superusuario sin cliente por acceso directo.
- Aislamiento: dos clientes y las tres consultas de datos del packing.
- Carga: fila sin fuente o sin fecha rechazada.
- E2E: modo avión en Chromium con el resumen del destino; si hay tiempo, celular real.
- Evaluación del asistente: set de preguntas con respuesta de referencia, ejecutado por el equipo (ver `validation.md`); no se declara aprobado nada sin ejecutar.
- Regresión: `pytest`, `node pruebas/js/reglas.test.mjs` y el flujo sin conexión existentes.

## Riesgos, alternativas y dependencias
- **Datos desactualizados.** El SAG cambia los requisitos sin aviso y no ofrece descarga. Mitigación: fuente y fecha en cada fila, aviso de antigüedad y enlace al SAG.
- **Errores al transcribir.** Las listas de plagas se copiaron desde capturas. Mitigación: revisión contra el buscador antes de cargar (DP-004-07).
- **Región del huerto.** Estados Unidos depende de ella y Frutika no la guarda (DP-004-01).
- **Alcance de tres países.** Europa existe como destino demo sin ficha; el asistente debe abstenerse y no inventar.
- **Alternativa descartada:** un modelo de lenguaje por API (D-003) o con embeddings; se evita por costo, dependencia de un proveedor y riesgo de respuestas sin fuente. El diseño del informe contemplaba fragmentos con embedding; este plan es más simple y debe declararse como diferencia respecto del informe cuando se actualice.
- **Dependencias:** ninguna nueva; scikit-learn ya está en `requirements.txt`.

## Documentos afectados
- `specs/README.md`: fila 004 pasa a borrador documental.
- `docs/PROYECTO.md`, `docs/ESTADO_PROYECTO.md`, `docs/DECISIONES.md` (D-004), `docs/TRAZABILIDAD.md`: ver cambios de esta fase.
- Al implementar: `docs/ARQUITECTURA_BASE.md`, `CONTEXTO_TECNICO_FRUTIKA.md` y la validación de esta spec.

## Decisiones para implementar
Cerradas el 2026-12-07 por Gabriel Del Pino: DP-004-01 a 02, 05 y 06 (D-005 a D-008). Pendientes: DP-004-03 (contraparte), 04 (mosca de la fruta, propuesta), 07 (revisar listas de plagas) y 08 (validación de Alan Rifo). Falta la autorización explícita de implementar. Esta fase termina antes del código.
