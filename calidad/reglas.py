"""Reglas de calidad. La misma lógica corre en la tablet (pwa/app/reglas.js) y aquí, donde el servidor
recalcula y manda. Límites: un valor igual al mínimo o al máximo es aceptado; una tolerancia igual al
porcentaje es aceptada.
"""
from decimal import Decimal, ROUND_HALF_UP

PARAMETROS = {
    'temperatura_c': 'Temperatura', 'brix': 'Brix', 'firmeza': 'Firmeza',
    'peso_fruto_g': 'Peso promedio del fruto', 'calibre_mm': 'Calibre', 'bloom_pct': 'Bloom',
}

# Límites de plausibilidad: no son rangos de calidad (esos los configura el jefe de calidad), sino lo físicamente posible.
# Sirven para atrapar errores de digitación (un Brix de 140, un bloom de 150 %); fuera de ellos la inspección se rechaza.
LIMITES = {
    'temperatura_c': (Decimal('-5'), Decimal('45')), 'brix': (Decimal('0'), Decimal('30')),
    'firmeza': (Decimal('0'), Decimal('1000')), 'peso_fruto_g': (Decimal('0.1'), Decimal('10')),
    'calibre_mm': (Decimal('5'), Decimal('30')), 'bloom_pct': (Decimal('0'), Decimal('100')),
}
MUESTRA_MAX = Decimal('100000')


def _d(v):
    if v is None or v == '':
        return None
    return Decimal(str(v))


def redondear(v):
    return Decimal(v).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def evaluar(valores, defectos, rangos, mercado):
    """valores: dict con muestra_g y parámetros; defectos: lista de (categoria, gramos);
    rangos: dict parametro -> (minimo, maximo); mercado: dict con tolerancias o None."""
    muestra = _d(valores.get('muestra_g'))
    if muestra is None:
        muestra = Decimal('1000')
    if muestra <= 0:
        raise ValueError('La muestra debe ser mayor que 0 g')
    if muestra > MUESTRA_MAX:
        raise ValueError(f'La muestra no puede superar {MUESTRA_MAX} g')
    for p, (mn, mx) in LIMITES.items():
        v = _d(valores.get(p))
        if v is not None and not (mn <= v <= mx):
            raise ValueError(f'{PARAMETROS[p]} {v} fuera de lo posible (entre {mn} y {mx})')
    if any((_d(g) or 0) < 0 for c, g in defectos):
        raise ValueError('Los gramos de defecto no pueden ser negativos')
    calidad = sum((_d(g) or 0 for c, g in defectos if c == 'calidad'), Decimal('0'))
    condicion = sum((_d(g) or 0 for c, g in defectos if c == 'condicion'), Decimal('0'))
    if calidad + condicion > muestra:
        raise ValueError('Los gramos con defecto superan la muestra')
    cal_pct = redondear(calidad * 100 / muestra)
    con_pct = redondear(condicion * 100 / muestra)
    sin_dano = redondear(100 - cal_pct - con_pct)

    alertas = []
    for p, nombre in PARAMETROS.items():
        v = _d(valores.get(p))
        if v is None or p not in rangos:
            continue
        mn, mx = (_d(x) for x in rangos[p])
        if mn is not None and v < mn:
            alertas.append({'tipo': 'rango', 'parametro': p, 'mensaje': f'{nombre} {v} bajo el mínimo {mn}'})
        elif mx is not None and v > mx:
            alertas.append({'tipo': 'rango', 'parametro': p, 'mensaje': f'{nombre} {v} sobre el máximo {mx}'})

    objetado = []
    if mercado:
        if cal_pct > _d(mercado['tolerancia_calidad_pct']):
            objetado.append(f"Defectos de calidad {cal_pct} % sobre la tolerancia {mercado['tolerancia_calidad_pct']} %")
        if con_pct > _d(mercado['tolerancia_condicion_pct']):
            objetado.append(f"Defectos de condición {con_pct} % sobre la tolerancia {mercado['tolerancia_condicion_pct']} %")
        if cal_pct + con_pct > _d(mercado['tolerancia_total_pct']):
            objetado.append(f"Defectos totales {cal_pct + con_pct} % sobre la tolerancia {mercado['tolerancia_total_pct']} %")
        cmin = _d(mercado.get('calibre_min_mm'))
        cal = _d(valores.get('calibre_mm'))
        if cmin is not None and cal is not None and cal < cmin:
            objetado.append(f'Calibre {cal} mm bajo el mínimo del mercado {cmin} mm')
    for m in objetado:
        alertas.append({'tipo': 'mercado', 'mensaje': m})
    return {
        'defectos_calidad_pct': cal_pct, 'defectos_condicion_pct': con_pct, 'sin_dano_pct': sin_dano,
        'alertas': alertas, 'fuera_de_rango': bool(alertas), 'resultado': 'OBJETADO' if objetado else 'APROBADO',
    }


def evaluar_inspeccion(insp):
    """Recalcula una Inspeccion ya guardada con los rangos vigentes de su variedad."""
    rangos = {r.parametro: (r.minimo, r.maximo) for r in insp.lote.variedad.rangos.filter(activo=True)}
    mercado = None
    if insp.mercado_id:
        m = insp.mercado
        mercado = {k: getattr(m, k) for k in ('tolerancia_calidad_pct', 'tolerancia_condicion_pct',
                                              'tolerancia_total_pct', 'calibre_min_mm')}
    valores = {p: getattr(insp, p) for p in list(PARAMETROS) + ['muestra_g']}
    defectos = [(d.tipo_defecto.categoria, d.gramos) for d in insp.defectos.select_related('tipo_defecto')]
    r = evaluar(valores, defectos, rangos, mercado)
    for k, v in r.items():
        setattr(insp, k, v)
    return r
