# Identidad y alcance del proyecto

| Campo | Información del proyecto |
|---|---|
| Nombre del producto | Frutika |
| Problema que busca resolver | En los packings de arándano el control de calidad se registra en papel o en un computador lejos del punto de inspección; los datos se digitan dos veces, sin fotos ni trazabilidad por lote, y los requisitos por mercado se consultan aparte. |
| Objetivo principal | Registrar la inspección en el punto de muestreo con una tablet, aunque no haya red, sincronizar sin pérdidas ni duplicados y entregar al supervisor consulta, alertas, trazabilidad y requisitos por destino. |
| Usuarios o actores | Operario de control de calidad, supervisor de calidad, gerente, administrador del cliente (packing). |
| Módulos existentes | 001 registro sin conexión, 002 sincronización, 003 panel y aislamiento entre clientes (ver `specs/README.md`). |
| Módulo o cambio solicitado | 004 asistente propio con requisitos del SAG por mercado (borrador documental del 2026-12-07 en `specs/004-asistente/`; sin código autorizado). |
| Alcance incluido | Packing de arándano fresco; un cliente piloto; tablets Android; panel web. |
| Exclusiones conocidas | Integración con FraterTI u otros ERP, certificados del SAG, ventas y facturación, modelo de visión en producción (opcional). |
| Tecnologías reales | Ver `CONTEXTO_TECNICO_FRUTIKA.md`. |
| Idioma / zona horaria | Español de Chile / America/Santiago. |
| Responsable de decisiones | Gabriel Del Pino (dueño del producto); Alan Rifo (líder técnico). |
| Hosting e integraciones | Prototipo: notebook con Docker y túnel de Cloudflare. Destino: Azure, región Chile Central (App Service B1 y PostgreSQL Flexible B1ms). |
