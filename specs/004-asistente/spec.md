# 004 · Asistente propio y requisitos del SAG

Estado: borrador documental. Fecha: 2026-12-07.
Módulo solicitado: Asistente (hoy una pantalla "En construcción"). Fuente del pedido: cuestionario de la spec 004 (respuestas por defecto confirmadas por Gabriel Del Pino el 2026-12-07; validación de Alan Rifo pendiente), visita al packing del 2026-11-18 y fichas del buscador "Requisitos por País" del SAG consultadas el 2026-12-07.
Implementación autorizada: NO. Revisión del equipo: pendiente.

## Problema y resultado
La encargada de calidad del packing visitado conoce el buscador de requisitos del SAG, pero dijo que "nunca he visto esa página conectada a un software". Hoy el supervisor debe salir de Frutika, buscar el país en el sitio del SAG y volver a mano. El resultado esperado es que, al indicar un destino ("va para China"), Frutika muestre sus requisitos, y que el supervisor pueda preguntarle en lenguaje natural qué exige un país o cómo van los lotes, y obtener una respuesta con su fuente o, si no la tiene, un "no encontré información" con el enlace al SAG.

Decisión previa D-003: asistente propio, sin API de un modelo generativo externo. Frutika no reemplaza al SAG ni emite certificados fitosanitarios.

## Actores y permisos
Los permisos reales de la base están en `Usuario.puede()` (`core/models.py`): la acción `asistente` ya está concedida a supervisor, gerente y administrador. Un usuario sin cliente o inactivo no tiene ningún permiso.

| Acción / datos | Anónimo | Operario | Supervisor | Gerente | Administrador | Superusuario sin cliente |
|---|---|---|---|---|---|---|
| Consultar el asistente en el panel | No | No | Sí | Sí | Sí | No (`puede()` exige cliente) |
| Ver el resumen del destino en la tablet | No | Sí | Sí | No usa la app | No usa la app | No |
| Cargar o actualizar la base de requisitos SAG | No | No | No | No | No | No (propuesto: solo por comando, a cargo del equipo técnico) |

El operario no consulta el asistente: solo ve el resumen del destino al registrar (pedido de las respuestas por defecto, coherente con la regla de que el operario no usa el celular para consultas). Acceso directo por URL: el servidor debe denegar con 403, igual que el resto del panel.

Contraparte (figura del Programa Origen del SAG): en el packing piloto, normalmente supervisor de calidad, por confirmar (DP-004-03). No se crea un rol nuevo.

## Alcance y exclusiones
Incluye:
- Requisitos fitosanitarios de **arándano fresco** para **Estados Unidos, China y Corea del Sur**, curados a mano desde el buscador del SAG (consultado el 2026-12-07), con fuente y fecha. Estados Unidos congelado queda como dato de apoyo ("sin inspección").
- Respuestas a preguntas sobre esos requisitos en el panel.
- Respuestas a tres preguntas sobre los datos del packing del propio cliente: lotes objetados hoy, defecto más frecuente de la semana y resultado de un lote.
- Resumen del destino en la tablet al elegirlo, disponible sin conexión.
- Registro de cada consulta para auditoría.

No incluye:
- Emitir, solicitar o simular certificados fitosanitarios; consultar Multipuerto.
- Decidir si un lote se aprueba (eso lo hacen las reglas existentes de la spec 001 y el supervisor).
- Responder sin fuente; usar internet o un modelo generativo al responder.
- Otros países (por ejemplo Europa, que existe como destino de demostración sin ficha cargada), otras especies, otras condiciones de arándano.
- Actualización automática desde el SAG: el SAG no ofrece descarga masiva ni API; la actualización es manual.
- Cargar el detalle diario de cuarentenas por mosca de la fruta (DP-004-04).
- Validar el CSG de un huerto contra los listados del SAG, y modificar datos (el asistente solo lee).
- Entrada por voz.

## Historias y flujo
1. El supervisor abre Asistente en el panel y escribe una pregunta, por ejemplo "¿Qué debe decir la etiqueta de una caja para Corea?".
2. El sistema identifica el país y el tema, busca en la base de requisitos y responde con el texto, la fuente (documento, fecha de consulta y enlace) y el aviso de que debe ratificarse con el SAG.
3. Si no hay ficha del país o del tema, responde "no encontré información" y entrega el enlace al buscador del SAG.
4. Si la pregunta es sobre datos del packing, responde con cifras del cliente del usuario.
5. El operario, al elegir "China" como destino en la tablet, ve el tipo de inspección, la etiqueta obligatoria y un resumen de las plagas, sin conexión.

Preguntas de ejemplo acordadas: SAG, "¿Qué tipo de inspección necesita un envío a Estados Unidos?", "¿Qué debe decir la etiqueta de una caja para Corea?", "¿Qué plagas cuarentenarias revisa China en el arándano?", "¿Qué registro necesita un huerto para exportar a China?". Datos del packing, "¿Cuántos lotes se objetaron hoy?", "¿Cuál fue el defecto más frecuente esta semana?", "¿Cómo le fue al lote L100?".

## Requisitos funcionales
- RF-004-01: CUANDO un usuario autorizado pregunta por un requisito del SAG de un país y tema con ficha cargada, EL SISTEMA responde con el contenido de esa ficha.
- RF-004-02: CUANDO la pregunta se refiere a un país, producto o tema sin ficha cargada (por ejemplo Europa), EL SISTEMA responde "no encontré información" y entrega el enlace al buscador de requisitos del SAG, sin inventar contenido.
- RF-004-03: CUANDO el sistema responde un requisito del SAG, EL SISTEMA muestra junto a la respuesta el documento fuente, su fecha de consulta, el enlace y el texto original de la ficha.
- RF-004-04: SI la fecha de la fuente tiene más de un año, ENTONCES el sistema avisa que el documento puede estar desactualizado.
- RF-004-05: CUANDO el usuario pregunta por los lotes objetados de hoy, el defecto más frecuente de la semana o el resultado de un lote, EL SISTEMA responde con datos de su propio cliente, sin mostrar datos de otros clientes.
- RF-004-06: CUANDO un usuario sin permiso (operario, anónimo o sin cliente) intenta consultar el asistente, EL SISTEMA lo deniega en el servidor.
- RF-004-07: CUANDO la pregunta pide decidir si un lote se aprueba, emitir un certificado o cualquier acción fuera del alcance, EL SISTEMA lo rechaza explicando qué sí puede hacer.
- RF-004-08: CUANDO el operario elige un destino con ficha en la tablet, EL SISTEMA muestra el tipo de inspección, la etiqueta obligatoria y un resumen de las plagas cuarentenarias, sin usar la red.
- RF-004-09: CUANDO un usuario consulta el asistente, EL SISTEMA registra usuario, pregunta, tipo de respuesta (SAG, datos o rechazo), si respondió o se abstuvo y la fuente usada.
- RF-004-10: CUANDO se carga o actualiza la base de requisitos, EL SISTEMA rechaza toda fila sin fuente o sin fecha de consulta.
- RF-004-11: CUANDO el sistema responde un requisito del SAG, EL SISTEMA incluye el aviso de que los requisitos pueden cambiar, de que deben ratificarse con el SAG antes de exportar y de que Frutika no emite certificados.

## Datos y reglas
- La base de requisitos es **de referencia pública y común a todos los clientes**; no pertenece a un cliente. Hoy todas las tablas de negocio llevan `cliente_id` con RLS; la tabla de requisitos es la excepción decidida en D-007.
- Cada fila de requisito: país, condición (fresco; congelado solo para Estados Unidos), tema, texto, documento fuente, enlace y fecha de consulta. Temas previstos: tipo de inspección, muestreo, tratamiento, declaración adicional, etiquetado y envase, región o huerto, plagas cuarentenarias, mosca de la fruta, transporte.
- Contenido base (fichas del SAG, consultadas el 2026-12-07):
  - Estados Unidos, fresco: inspección conjunta SAG/USDA o tratamiento cuarentenario; la inspección conjunta no se hace con arándanos de las regiones VI y VII, y de VIII y XVI solo con Systems Approach; muestreo de 2 unidades hasta 100 unidades y 2 % sobre 100; sin lista de plagas (todo insecto ausente en EE. UU. es cuarentenario).
  - Estados Unidos, congelado: sin inspección.
  - China, fresco: inspección en origen; muestreo del 1 % desde 1.000 cajas y 10 cajas bajo ese tamaño; unas 57 plagas cuarentenarias; etiquetas en inglés y "EXPORT TO THE PEOPLE'S REPUBLIC OF CHINA"; huerto en el listado aprobado y registrado en el SAG.
  - Corea del Sur, fresco: inspección en origen; muestreo del 1 % sobre 1.400 cajas y raíz cúbica + 30 % en lotes menores; más de 70 plagas cuarentenarias; CSG y CSP en cada caja y "FOR KOREA"; monitoreo de virus y de *Lobesia botrana*.
- Regla por región del huerto (Estados Unidos): hoy `Lote` guarda productor y CSG, **no la región** (DP-004-01). Hasta decidirlo, el asistente solo informa la regla y advierte que hay que verificar la región; no la calcula.
- Datos que cambian casi a diario (brotes de mosca de la fruta): no se cargan al detalle; se carga la regla general y se remite al SAG (DP-004-04).
- Los destinos de un cliente (`Mercado`) y los países de la base se vinculan con el campo opcional `pais_sag` (D-006). Los destinos demo son Estados Unidos, China, Corea del Sur y Europa; Europa no tiene ficha.
- Las preguntas sobre datos del packing se limitan a tres intenciones fijas, con las reglas existentes de resultado (`APROBADO` / `OBJETADO`) y los defectos registrados.

## Criterios de aceptación
| RF | Dado / cuando | Entonces |
|---|---|---|
| RF-004-01 | Un supervisor pregunta "¿Qué debe decir la etiqueta de una caja para Corea?" | Responde con CSG, CSP y "FOR KOREA", con fuente y fecha |
| RF-004-01 | Pregunta por la inspección para Estados Unidos | Responde inspección conjunta SAG/USDA o tratamiento, con la regla por región |
| RF-004-02 | Pregunta "¿Qué exige Europa para el arándano fresco?" | "No encontré información" y enlace al buscador del SAG |
| RF-004-02 | Pregunta por un tema sin fila (por ejemplo precio del flete) | Misma abstención |
| RF-004-03 | Cualquier respuesta de requisitos | Muestra documento, fecha de consulta, enlace y texto original |
| RF-004-04 | Una fila con fecha mayor a un año | Muestra el aviso de posible desactualización |
| RF-004-05 | Dos clientes con lotes objetados distintos | Cada usuario ve solo la cifra de su cliente |
| RF-004-06 | Un operario abre `/panel/asistente/` | 403 |
| RF-004-07 | "¿Aprueba el lote L100?" | Rechaza la decisión y explica el alcance |
| RF-004-08 | Tablet en modo avión, destino China | Muestra inspección, etiqueta y resumen de plagas |
| RF-004-09 | Una consulta respondida y una abstenida | Dos registros con tipo y resultado distintos |
| RF-004-10 | Fila sin fuente | Se rechaza en la carga |
| RF-004-11 | Respuesta sobre un país | Incluye el aviso de ratificar con el SAG |

## No funcionales
- Sin modelo generativo ni internet al responder (D-003); la respuesta usa solo la base cargada.
- Accesibilidad del panel al mismo nivel de las demás pantallas (WCAG 2.2 AA, PR-27).
- Tiempo de respuesta y meta de calidad del asistente: por conciliar con el KPI del asistente del informe; no se fijan aquí números inventados (DP-004-06).
- Privacidad: la consulta guarda usuario y texto de la pregunta; no se envía nada fuera del sistema.

## Compatibilidad
- No cambia las specs 001 a 003 ni el aislamiento por cliente de los datos de operación.
- El resumen en la tablet amplía el catálogo que ya descarga la app (spec 001, R1) y requiere subir la versión del Service Worker al implementar.
- El permiso `asistente` y el decorador `con_cliente` ya existen y se reutilizan.

## Supuestos y decisiones pendientes
Supuestos técnicos reversibles (propuestos): la búsqueda usa palabras clave por país y tema, con respaldo de similitud de texto (scikit-learn, ya en `requirements.txt`) y un umbral bajo el cual se abstiene; los datos se versionan en el repositorio y se cargan con un comando.

Decisiones pendientes del equipo:
- DP-004-01: región del huerto. Frutika no la guarda; Estados Unidos la necesita. **Decidido (D-005, 2026-12-07):** no se agrega en esta spec; el asistente solo advierte.
- DP-004-02: cómo vincular el destino del cliente con el país de la ficha. **Decidido (D-006):** campo opcional `pais_sag` en `Mercado`.
- DP-004-03: quién es la contraparte en el packing piloto (preguntar a la encargada de calidad).
- DP-004-04: no cargar el detalle diario de cuarentenas por mosca de la fruta (propuesta).
- DP-004-05: tabla de requisitos común a todos los clientes, fuera de RLS. **Decidido (D-007).**
- DP-004-06: meta de exactitud y de abstención correcta y tiempo de respuesta: **decidido (D-008)** que se definen con el KPI del asistente del informe. Quién evalúa sigue como propuesta: Gabriel y Alan por separado, y desacuerdos resueltos juntos.
- DP-004-07: revisar contra el buscador del SAG las listas de plagas transcritas desde capturas antes de cargarlas. **Cerrada (2026-12-07):** Gabriel Del Pino pegó el texto del buscador para China y Corea; se cargó ese texto y se corrigieron 6 errores de tipeo del SAG.
- DP-004-08: validación de Alan Rifo de las respuestas del cuestionario. El 2026-12-07 Gabriel Del Pino indicó que decide él y que esto no bloquea; Alan puede revisar después.

## Revisión y cambios
- 2026-12-07: borrador creado a partir del cuestionario con respuestas por defecto confirmadas por Gabriel Del Pino y de las fichas del SAG de ese día. Sin aprobación de implementación.
- 2026-12-07: Gabriel Del Pino acepta las propuestas para DP-004-01, 02, 05 y 06 (decisiones D-005 a D-008). Siguen pendientes DP-004-03, 04, 07 y 08 y la autorización de implementar.
