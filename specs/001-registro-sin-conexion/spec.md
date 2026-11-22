# 001 · Registro de inspección sin conexión

**Actor:** operario de control de calidad (también supervisor). **Casos de uso:** UC-02 a UC-07. **KPI:** KPI-02, KPI-05.

## Requisitos
- R1. CUANDO el operario ingresa por primera vez con red, EL SISTEMA descarga variedades, rangos, mercados y defectos y los guarda en la tablet.
- R2. CUANDO el operario guarda una inspección sin red, EL SISTEMA la guarda en la tablet con un identificador único generado localmente y la marca como pendiente.
- R3. CUANDO la aplicación se cierra o la tablet se reinicia sin red, EL SISTEMA conserva todas las inspecciones pendientes.
- R4. CUANDO un valor queda fuera del rango de la variedad, EL SISTEMA lo marca y muestra una alerta antes de guardar, sin usar la red.
- R5. CUANDO el operario ingresa los gramos de cada defecto, EL SISTEMA calcula el porcentaje de calidad, de condición y sin daño sobre la muestra.
- R6. CUANDO los defectos superan la tolerancia del mercado de destino o el calibre está bajo su mínimo, EL SISTEMA muestra el resultado OBJETADO con el motivo.
- R7. CUANDO los gramos con defecto superan la muestra, EL SISTEMA no permite guardar.
- R8. CUANDO el operario adjunta una foto, EL SISTEMA la reduce a 1.280 píxeles y la guarda en la misma transacción que la inspección.

## Fuera de alcance
Ingreso por voz, lectura de etiquetas, sugerencia por visión (spec futura).
