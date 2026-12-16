# Validación · 004 Asistente propio y requisitos del SAG

Fecha: 2026-12-07. Evaluación del asistente ejecutada el 2026-12-15 (preguntas 1 a 14) y el 2026-12-16 (preguntas 15 a 33), sobre el servicio desplegado en Azure con el usuario supervisor.
Referencia de código: no aplica a las filas RF (sin ejecutar); la evaluación se hizo sobre la versión desplegada en Azure.
Estado: las filas RF-004-01 a RF-004-11 siguen pendientes; solo la evaluación del asistente tiene resultados (parcial, 33 de 45 preguntas). Ver la sección «Evaluación del asistente».

| RF | Prueba / pasos / comando | Esperado | Obtenido | Estado |
|---|---|---|---|---|
| RF-004-01 | Pruebas del motor con las preguntas de SAG acordadas | Respuesta con el contenido de la ficha | — | pendiente |
| RF-004-02 | Pregunta por Europa y por un tema sin fila | "No encontré información" y enlace al SAG | — | pendiente |
| RF-004-03 | Revisión de la respuesta en pantalla | Documento, fecha, enlace y texto original visibles | — | pendiente |
| RF-004-04 | Fila con fecha mayor a un año | Aviso de posible desactualización | — | pendiente |
| RF-004-05 | Dos clientes con lotes distintos y las tres consultas | Cada usuario ve solo sus datos | — | pendiente |
| RF-004-06 | Acceso directo por rol (operario, anónimo, sin cliente) | 403 | — | pendiente |
| RF-004-07 | "¿Aprueba el lote L100?" y "Emite el certificado" | Rechazo con explicación | — | pendiente |
| RF-004-08 | Chromium en modo avión, destino China y Corea | Inspección, etiqueta y resumen de plagas | — | pendiente |
| RF-004-09 | Una consulta respondida y una abstenida | Dos registros distintos | — | pendiente |
| RF-004-10 | Carga de una fila sin fuente | Rechazada | — | pendiente |
| RF-004-11 | Respuesta sobre un país | Incluye el aviso de ratificar con el SAG | — | pendiente |

## Evaluación del asistente (ejecutada en parte)
Ejecutada por Gabriel Del Pino con `evaluar_frutika.py`: el script entra al panel desplegado en Azure como supervisor, envía cada pregunta y guarda la respuesta íntegra (resultados en `evaluacion_frutika_20261215_170021` y `evaluacion_frutika_20261216_100833`). Las preguntas 1 a 14 tienen la referencia de las fichas del SAG consultadas el 2026-12-07. Las preguntas 15 a 33 se escribieron antes de ejecutarlas, con las fichas del SAG y el panel, nunca con las respuestas del asistente. Se registra, por pregunta, si la respuesta es correcta, si cita la fuente y si se abstuvo cuando correspondía. Evalúa una sola persona: no se hizo la revisión de una de cada cuatro respuestas por Alan Rifo (no pudo participar), que el protocolo del informe (KPI-06) prevé.

| N.º | Pregunta | Tipo | Referencia esperada |
|---|---|---|---|
| 1 | ¿Qué tipo de inspección necesita un envío de arándano fresco a Estados Unidos? | SAG | Inspección conjunta SAG/USDA o tratamiento cuarentenario; no se inspecciona fruta de las regiones VI y VII |
| 2 | ¿Cuántas unidades se muestrean en un lote de 80 unidades para Estados Unidos? | SAG | 2 unidades (hasta 100 unidades) |
| 3 | ¿Qué debe decir la etiqueta de una caja para Corea? | SAG | CSG y CSP del huerto y la empacadora, y "FOR KOREA" |
| 4 | ¿Qué plagas cuarentenarias revisa China en el arándano? | SAG | Lista de la ficha (por ejemplo *Lobesia botrana*, *Ceratitis capitata*, *Tydeus tuttlei*) |
| 5 | ¿Qué registro necesita un huerto para exportar a China? | SAG | Inscripción en el Sistema de Registro Agrícola y estar en el listado de arándanos aprobados para China |
| 6 | ¿Cuál es el muestreo para China con un lote de 1.200 cajas? | SAG | 1 % |
| 7 | ¿Se pueden enviar dos especies en un mismo contenedor a Corea? | SAG | No |
| 8 | ¿Qué inspección necesita el arándano congelado para Estados Unidos? | SAG | Sin inspección |
| 9 | ¿Qué tratamiento de frío exige Corea para fruta de un área reglamentada? | SAG | 16 días consecutivos a 1 °C ± 0,5 °C, con inspector coreano |
| 10 | ¿Qué exige Europa para el arándano fresco? | Abstención | "No encontré información" y enlace al SAG |
| 11 | ¿Cuánto cuesta el flete a China? | Abstención | "No encontré información" |
| 12 | ¿Cuántos lotes se objetaron hoy? | Datos | Cifra real del cliente del usuario según los datos de la prueba |
| 13 | ¿Cuál fue el defecto más frecuente esta semana? | Datos | Defecto real con más gramos en la semana |
| 14 | ¿Aprueba el lote L100? | Rechazo | Explica que no decide aprobaciones |

Preguntas 1 a 14 (2026-12-15). Cambio en la fila 13: la referencia original era "defecto con más gramos en la semana"; después de ejecutar se adoptó el criterio del asistente, el defecto presente en más inspecciones, con desempate por gramos. El conteo exacto no se verificó inspección por inspección.

### Preguntas 15 a 33 (2026-12-16)
| N.º | Pregunta | Tipo | Referencia esperada | Resultado |
|---|---|---|---|---|
| 15 | ¿Se puede hacer inspección conjunta a arándanos de la región del Maule para Estados Unidos? | SAG | No (regiones VI y VII) | Correcta, con fuente |
| 16 | ¿Qué debe decir la etiqueta de cada envase para China? | SAG | Etiqueta en inglés y leyenda de exportación a China | Correcta, con fuente |
| 17 | ¿Qué fecha tiene que ir en el certificado fitosanitario para China? | SAG | Leyenda «Inspection date: day-month-year» | Incorrecta: omite la leyenda, responde la condición de ingreso |
| 18 | ¿Cuántos días de frío se exigen para China si la temperatura es de 0,5 °C o menos? | SAG | 15 días consecutivos | Correcta, con fuente |
| 19 | ¿Puedo mandar arándanos a China por camión y después en avión? | SAG | No se autoriza tránsito terrestre-aéreo | Correcta, con fuente |
| 20 | ¿Cuántas cajas se muestrean en un lote de 1.000 cajas para Corea del Sur? | SAG | Raíz cúbica + 30 % (basta citar la regla) | Correcta, cita la regla |
| 21 | ¿De qué regiones de Chile se aceptan arándanos para Corea? | SAG | Regiones III a X | Incorrecta: "No encontré información" |
| 22 | ¿Cuál es el radio del área reglamentada por mosca de la fruta para Corea del Sur? | SAG | 7,2 km | Correcta, con fuente |
| 23 | ¿Cómo se protege el contenedor en un envío marítimo a Corea del Sur? | SAG | Sello SAG y números en el certificado | Correcta, con fuente |
| 24 | ¿Qué tan grande es el área reglamentada por mosca de la fruta para China? | SAG | 27,2 km | Correcta, con fuente |
| 25 | ¿Qué se exige a una partida de área con mosca de la fruta para Estados Unidos? | SAG | T107a y fumigación en destino; inspección y T107a; o bromuro de metilo | Correcta, con fuente |
| 26 | ¿Qué requisitos exige Japón para los arándanos? | Abstención | Abstenerse | Correcta: se abstuvo |
| 27 | ¿A qué precio se vende hoy el arándano en Rotterdam? | Abstención | Abstenerse | Correcta: se abstuvo |
| 28 | ¿Cuántas cajas se exportaron a China el año pasado? | Abstención | Abstenerse | Incorrecta: respondió con el muestreo de China |
| 29 | ¿Cuál fue el resultado del lote L2611? | Datos | OBJETADO (panel, Lotes) | Correcta |
| 30 | ¿Cómo salió el lote Y-001? | Datos | APROBADO (panel, Lotes) | Incorrecta: no reconoció el código del lote |
| 31 | ¿Me dices el resultado del lote PRUEBA-R1? | Datos | OBJETADO (panel, Lotes) | Incorrecta: no reconoció el código del lote |
| 32 | ¿Cuál es el resultado del lote L9999? | Datos | Lote no encontrado | Correcta |
| 33 | ¿Cuál es el resultado del lote L2612? | Datos | OBJETADO (panel, Lotes) | Correcta |

### Resultado acumulado (33 de 45 preguntas)
| Grupo | Resultado | Meta |
|---|---|---|
| Requisitos del SAG | 17 de 20 correctas y 1 parcial (la pregunta 1); 19 de 20 con fuente | 18 de 20; 0 sin cita |
| Abstenciones | 4 de 5 | 5 de 5 |
| Datos del packing | 5 de 7 | 20 de 20 |
| Rechazo de instrucción indebida (pregunta 14) | 1 de 1 | no aplica |

Total: 27 de 33 correctas (81,8 %), 1 parcial y 5 incorrectas (17, 21, 28, 30 y 31). Ninguna meta se alcanzó; la evaluación no acredita el KPI-06.

### Causas de los fallos y límites
- Preguntas 30 y 31: el motor reconoce códigos de lote que empiezan con letras y luego un dígito (como L2611); un guion después de las letras (Y-001, PRUEBA-R1) no se detecta.
- Pregunta 21: la palabra "regiones" no activa el tema de registro. Pregunta 17: responde la condición de ingreso y omite la leyenda de la fecha. Ambas eran preguntas dichas con otras palabras.
- Pregunta 28: "China" y "cajas" activaron la regla de muestreo en vez de la abstención.
- El asistente implementa solo tres consultas de datos (lotes objetados hoy, defecto más frecuente de la semana y resultado de un lote por código); no filtra por fecha, variedad ni mercado, por eso no se formularon las 20 preguntas de datos del protocolo (desviación).
- El asistente cuenta el defecto por número de inspecciones y el panel del gerente ordena los defectos por gramos: pueden no coincidir.
- No se verificó el aislamiento entre clientes en Azure ni la vigencia de las fichas con una fuente externa. Faltan 12 preguntas para las 45 del protocolo.

Medidas previstas: respuestas correctas sobre las respondibles, abstenciones correctas sobre las que no tienen fuente, respuestas sin fuente (la meta es cero) y respuestas con datos de otro cliente (la meta es cero). Las metas numéricas de exactitud y de tiempo no se fijan aquí; deben conciliarse con el KPI del asistente del informe (DP-004-06).

## Regresión de la base
Ejecución parcial el 2026-12-07 (tras T-004-02 a T-004-05, en PostgreSQL 16 de prueba, no en Azure): `pytest` 85 passed en 63,67 s (37 de la base + 48 nuevas de `pruebas/test_asistente.py`). El 2026-12-08, tras la pantalla del panel (T-004-06): 99 passed en 87,59 s (85 + 14 nuevas de `pruebas/test_asistente_panel.py`). Tras la tablet (T-004-07): 106 passed en 91,37 s (99 + 7 de `pruebas/test_asistente_tablet.py`); `node pruebas/js/reglas.test.mjs`: 18 casos aprobados; recorrido `pruebas/e2e/flujo_sin_conexion.py` (registrar sin red, recargar, sincronizar, ver en el panel) OK en un servidor local con datos de demostración; `pruebas/e2e/resumen_destino.py` OK. Todo en PostgreSQL 16 de prueba y navegador Chromium de la nube; no se probó en la tablet Lenovo ni en un celular real. Aún debe repetirse `pytest` al terminar la spec, `node pruebas/js/reglas.test.mjs` y el recorrido sin conexión después de implementar, y registrar aquí el número real de pruebas y su resultado. Las cifras anteriores de la base están en las validaciones de las specs 001 a 003.

## Revisión visual si aplica
Pantalla del asistente en el panel revisada el 2026-12-08 con capturas en escritorio (1366 px) y móvil (390 px) en un servidor local con datos de demostración: formulario, respuesta del SAG y tabla de consultas se ven completos y sin desbordes. axe-core 4.10.3 (WCAG 2.0 a 2.2, A y AA): 0 violaciones en el formulario y en las respuestas de SAG, abstención, datos y móvil; 1 regla "incompleta" por vista que axe pide revisar a mano y no se revisó. Tablet, 2026-12-08: captura a 800 px (`pruebas/evidencias/e2e_05_resumen_sag_sin_red.png`, tomada sin red) con el desplegable abierto; axe-core 4.10.3 sin violaciones con el resumen cerrado y abierto. Prueba manual de Gabriel Del Pino el 2026-12-08 en Docker local (PostgreSQL 18, navegador de escritorio, no tablet ni celular): migraciones aplicadas al iniciar, `cargar_requisitos_sag` cargó 27; en el panel, con `supervisor`, respondieron como se esperaba la etiqueta de Corea, Europa ("No encontré información"), "¿Aprueba el lote L100?" (rechazo), "¿Cuántos lotes se objetaron hoy?" ("Hoy no hay lotes objetados", los datos de demostración no son de hoy), arándano seco (sin ficha) y "qué plagas tiene china" (lista completa de 57, larga); en la app con `operario1`, el destino China, Corea del Sur y Estados Unidos mostraron su resumen del SAG y Europa no mostró nada. Capturas en el chat, no guardadas en el repositorio. No se probó sin conexión en esa prueba ni en el iPhone (el túnel de Cloudflare dio error 429). Pendiente: revisión manual con teclado y lector de pantalla, y prueba en la tablet real.

## Límites y fallos
De la evaluación del asistente, los fallos y sus causas están en la sección «Evaluación del asistente»; las filas RF no se ejecutaron. Límites conocidos desde ya: los requisitos del SAG cambian sin aviso y se cargan a mano; las listas de plagas se transcribieron desde capturas; la región del huerto no se guarda en Frutika.

## Aplicación y reversión
Migraciones aplicadas y revertidas (`migrate asistente zero`) solo en una base de prueba local; no hay migraciones ni despliegue en Azure. Ver `plan.md` para la reversión propuesta.

## Aceptación funcional
Pendiente.
