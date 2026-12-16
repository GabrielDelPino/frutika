# Tareas · 004 Asistente propio y requisitos del SAG

Spec: [spec.md](spec.md). Plan: [plan.md](plan.md).
Estado: en implementación parcial. Implementación autorizada: T-004-02 a T-004-05 (2026-12-07) T-004-06, la pantalla del panel (2026-12-08), y T-004-07, la tablet (2026-12-08), por Gabriel Del Pino. T-004-09 ejecutada en parte por Gabriel Del Pino (evaluación del 2026-12-15 y 2026-12-16). No autorizadas: T-004-08 y T-004-10 ni el despliegue.
No ejecutar tareas de código por el hecho de aparecer aquí.

- [ ] T-004-01 — Cerrar las decisiones críticas con el equipo (DP-004-01, 02, 05 y 06) y validar el cuestionario con Alan Rifo (DP-004-08).
  - Avance: DP-004-01, 02, 05 y 06 cerradas por Gabriel Del Pino el 2026-12-07 (D-005 a D-008). Falta la validación de Alan Rifo.
  - RF: todos.
  - Depende de: ninguna.
  - Hecho cuando: cada decisión queda registrada en `docs/DECISIONES.md` o descartada con motivo.
- [x] T-004-02 — Preparar el archivo de datos de requisitos para Estados Unidos, China y Corea del Sur y revisarlo contra el buscador del SAG.
  - Avance 2026-12-07: `asistente/datos/requisitos_sag.json` creado con 27 filas (EE. UU. fresco y congelado, China, Corea del Sur), cada una con fuente, enlace y fecha de consulta 2026-12-07. Listas de plagas de China (57) y Corea del Sur (71 entradas) revisadas el 2026-12-07 contra el texto que Gabriel Del Pino copió del buscador (DP-004-07 cerrada): se reemplazaron por el texto copiado, con el grupo de cada plaga, y se corrigieron 6 errores de tipeo del propio SAG en nombres científicos (Phytophthora, ringspot, Siphoninus, inaequalis, Verticillium y Phyllocoptruta), anotados en la misma fila.
  - RF: RF-004-01, RF-004-03, RF-004-10.
  - Depende de: T-004-01.
  - Archivos previstos: `asistente/datos/requisitos_sag.json`.
  - Hecho cuando: cada fila tiene fuente y fecha de consulta, y las listas de plagas coinciden con el buscador (DP-004-07).
- [x] T-004-03 — Crear los modelos `RequisitoSAG` y `ConsultaAsistente`, su migración (con RLS en la segunda) y el comando de carga.
  - RF: RF-004-09, RF-004-10.
  - Depende de: T-004-01, T-004-02.
  - Archivos previstos: `asistente/models.py`, `asistente/migrations/`, `asistente/management/commands/`.
  - Hecho cuando: la migración se aplica en una base de prueba, el comando rechaza una fila sin fuente y la carga de las tres fichas termina sin errores.
- [x] T-004-04 — Implementar el motor de consulta (país, tema, alias, abstención con enlace al SAG, aviso de antigüedad y rechazo de acciones fuera de alcance).
  - RF: RF-004-01, RF-004-02, RF-004-04, RF-004-07, RF-004-11.
  - Depende de: T-004-03.
  - Archivos previstos: `asistente/motor.py`.
  - Hecho cuando: las pruebas del motor con las preguntas acordadas pasan.
- [x] T-004-05 — Implementar las tres consultas sobre datos del packing, bajo RLS.
  - RF: RF-004-05.
  - Depende de: T-004-03.
  - Archivos previstos: `asistente/datos_packing.py`.
  - Hecho cuando: con dos clientes cada usuario ve solo sus cifras.
- [x] T-004-06 — Reemplazar el marcador de la pantalla del asistente por el formulario y la respuesta con fuente.
  - RF: RF-004-03, RF-004-06, RF-004-09, RF-004-11.
  - Depende de: T-004-04, T-004-05.
  - Archivos previstos: `asistente/views.py`, `asistente/templates/asistente/asistente.html`.
  - Avance 2026-12-08: formulario por POST con CSRF, respuesta con fuente, fecha de consulta, enlace, texto de la ficha y avisos, abstención con enlace al buscador, rechazo con explicación del alcance, y tabla con las últimas cinco consultas del propio usuario. Pruebas en `pruebas/test_asistente_panel.py` (14). Revisión axe-core (WCAG 2.0 a 2.2, A y AA) del formulario y de cuatro respuestas (SAG, abstención, datos y móvil de 390 px): 0 violaciones. Una primera pasada halló un fallo de contraste en el aviso de abstención y se corrigió. No se hizo revisión manual con teclado ni lector de pantalla.
  - Hecho cuando: un supervisor consulta y recibe respuesta con fuente; un operario recibe 403; el recorrido de accesibilidad no empeora.
- [x] T-004-07 — Agregar el resumen de destino al catálogo y mostrarlo en la tablet; subir la versión del Service Worker.
  - RF: RF-004-08.
  - Depende de: T-004-03 y D-006.
  - Archivos previstos: `api/views.py`, `pwa/app/app.js`, `pwa/app/index.html`, `pwa/app/sw.js`.
  - Hecho cuando: en modo avión, al elegir China o Corea aparecen inspección, etiqueta y resumen de plagas.
- [ ] T-004-08 — Escribir las pruebas automáticas (motor, permisos por rol, aislamiento, carga, plantilla).
  - RF: RF-004-01 a RF-004-11.
  - Depende de: T-004-04, T-004-05, T-004-06.
  - Avance 2026-12-08: el catálogo (`/api/catalogo/`) trae `requisitos_sag` por destino (inspección, región del huerto en EE. UU., etiquetado y envase, y resumen de plagas con cantidad y ejemplos), calculado por `asistente/resumen.py`; la app lo muestra en un desplegable bajo el destino, sin red; `sw.js` pasó de v7 a v8. El destino se vincula con `Mercado.pais_sag` y, si está vacío, por coincidencia exacta del nombre del destino con el país de la ficha (propuesta añadida al implementar, para no exigir una migración de datos en Azure; reversible). Las tablets con un catálogo antiguo no muestran el resumen hasta sincronizar.
  - Hecho cuando: las pruebas nuevas y la regresión existente pasan, y el número real queda en `validation.md`.
- [ ] T-004-09 — Ejecutar la evaluación del asistente con el set de preguntas y registrar los resultados. Ejecutada en parte el 2026-12-15 y 2026-12-16 por Gabriel Del Pino: 33 de 45 preguntas, metas no alcanzadas; no se hizo la revisión de Alan; ver `validation.md`.
  - RF: RF-004-01, RF-004-02, RF-004-05, RF-004-07.
  - Depende de: T-004-04, T-004-05, T-004-06.
  - Hecho cuando: Gabriel y Alan evalúan por separado, se resuelven los desacuerdos y los resultados reales quedan en `validation.md`.
- [ ] T-004-10 — Validar y actualizar documentación.
  - RF: todos.
  - Depende de: tareas anteriores.
  - Hecho cuando: resultados reales en `validation.md`, trazabilidad, estado y arquitectura actualizados.

## Autorización posterior
2026-12-07, Gabriel Del Pino, en el chat: autoriza empezar con los datos, los modelos, el motor y las consultas del packing (T-004-02 a T-004-05), sin tocar la tablet ni el despliegue. Indica además que decide él y que la validación de Alan Rifo no bloquea (DP-004-08 deja de ser un bloqueo). Las demás tareas requieren una autorización posterior.
2026-12-08, Gabriel Del Pino, en el chat: autoriza seguir con la pantalla del panel (T-004-06). Después, el mismo día, pregunta si no conviene hacer también la tablet para mostrarla al profesor y responde "Sí, autorizo T-004-07" a la pregunta de si autoriza la tablet, sin desplegar en Azure. Siguen sin autorizar la evaluación, la validación final y el despliegue; la forma de mostrarlo en la demo se decide esa noche con las pruebas listas. No confundir la aprobación de los requisitos con la autorización de desplegar en Azure.

## Ejecución
| Fecha | Tarea | Archivos / comando | Resultado / pendiente |
|---|---|---|---|
| 2026-12-07 | T-004-02 | `asistente/datos/requisitos_sag.json` (27 filas) | Archivo creado; listas de plagas revisadas contra el texto del buscador (DP-004-07 cerrada); pytest 85 passed después del cambio |
| 2026-12-07 | T-004-03 | `asistente/models.py` (`RequisitoSAG`, `ConsultaAsistente`), `calidad/models.py` (`Mercado.pais_sag`), migraciones `asistente/0001_initial`, `asistente/0002_rls`, `calidad/0006_mercado_pais_sag`, comando `cargar_requisitos_sag` | Migraciones aplicadas y revertidas (`migrate asistente zero`) en base de prueba; carga de 27 filas sin errores y repetida sin duplicar; el comando rechaza filas sin fuente, enlace, texto o fecha. `makemigrations --check` sin cambios. No aplicadas en Azure |
| 2026-12-07 | T-004-04 | `asistente/motor.py` | Motor con país y tema, respaldo TF-IDF con umbral, abstención con enlace al SAG, aviso de antigüedad, aviso legal y rechazo de acciones fuera de alcance. Pruebas del motor pasan (ver abajo) |
| 2026-12-07 | T-004-05 | `asistente/datos_packing.py` | Tres consultas con filtro por cliente y RLS; pruebas con dos clientes pasan |
| 2026-12-08 | T-004-06 | `asistente/views.py`, `asistente/templates/asistente/asistente.html`, `pruebas/test_asistente_panel.py` | Pantalla con formulario, respuesta con fuente y últimas consultas; pytest 99 passed (85 + 14 nuevas) en base de prueba; axe-core sin violaciones en 5 vistas; no desplegada |
| 2026-12-08 | T-004-07 | `asistente/resumen.py`, `api/views.py`, `pwa/app/app.js`, `index.html`, `estilos.css`, `sw.js` (v8), `pruebas/test_asistente_tablet.py`, `pruebas/e2e/resumen_destino.py` | Resumen del SAG en la tablet sin red; pytest 106 passed (99 + 7 nuevas); `node pruebas/js/reglas.test.mjs` 18 casos; recorrido `flujo_sin_conexion.py` OK; `resumen_destino.py` OK; axe-core sin violaciones; no desplegada |
| 2026-12-07 | Verificación | `PGPASSWORD=frutika python -m pytest` (cloud, PostgreSQL 16) | 85 passed en 63,67 s (37 de la base + 48 nuevas). Al probar el motor con el cuestionario aparecieron 4 fallos reales (un `envío` activaba transporte; `lote de 80 unidades` se leía como consulta de lote; `objetaron` no se reconocía; faltaba la regla de dos especies en transporte) y se corrigieron con prueba de regresión. No se ejecutaron `node pruebas/js/reglas.test.mjs` ni el recorrido sin conexión |

## Reanudación
Última acción real: tablet (T-004-07) el 2026-12-08 (pytest 106 passed en base de prueba, `node` 18 casos, recorrido sin conexión OK). Siguiente paso: decidir cómo mostrarlo en la demo del 9-12; pedir autorización para T-004-09 (evaluación), T-004-10 y el despliegue. Evaluación del asistente ejecutada en parte el 2026-12-15 y 2026-12-16 (33 de 45 preguntas); ver `validation.md`. Fase permitida: implementar hasta T-004-07. Bloqueos: ninguno crítico; pendientes DP-004-03 y 04; DP-004-07 cerrada; DP-004-08 no bloquea.

## Aceptación del usuario
Pendiente; no marcarla automáticamente después de ejecutar tests.
