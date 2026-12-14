"""KPI-05: alertas de rango y resultado por mercado en los casos de borde (dentro, en el límite y fuera)."""
from decimal import Decimal
import pytest
from calidad.reglas import evaluar

RANGOS = {'temperatura_c': ('0', '20'), 'brix': ('10', None), 'calibre_mm': ('10', None)}
CHINA = {'tolerancia_calidad_pct': '5', 'tolerancia_condicion_pct': '3', 'tolerancia_total_pct': '7', 'calibre_min_mm': '14'}


@pytest.mark.parametrize('param,valor,alerta', [
    ('temperatura_c', '20', False), ('temperatura_c', '20.01', True), ('temperatura_c', '0', False), ('temperatura_c', '-0.1', True),
    ('brix', '10', False), ('brix', '9.99', True), ('calibre_mm', '10', False), ('calibre_mm', '9.9', True),
    ('brix', None, False),
])
def test_rango_en_limites(param, valor, alerta):
    r = evaluar({'muestra_g': 1000, param: valor}, [], RANGOS, None)
    assert any(a.get('parametro') == param for a in r['alertas']) is alerta


@pytest.mark.parametrize('cal,con,res', [
    (50, 0, 'APROBADO'),      # 5,00 % calidad = tolerancia: aceptado
    (51, 0, 'OBJETADO'),      # 5,10 % > 5 %
    (0, 30, 'APROBADO'),      # 3,00 % condición = tolerancia
    (0, 31, 'OBJETADO'),
    (45, 26, 'OBJETADO'),     # total 7,10 % > 7 %
    (40, 30, 'APROBADO'),     # total 7,00 %
])
def test_tolerancias_mercado(cal, con, res):
    r = evaluar({'muestra_g': 1000, 'calibre_mm': 15}, [('calidad', cal), ('condicion', con)], {}, CHINA)
    assert r['resultado'] == res


def test_calibre_minimo_mercado():
    assert evaluar({'muestra_g': 1000, 'calibre_mm': 14}, [], {}, CHINA)['resultado'] == 'APROBADO'
    assert evaluar({'muestra_g': 1000, 'calibre_mm': 13.99}, [], {}, CHINA)['resultado'] == 'OBJETADO'


def test_porcentajes_como_el_packing():
    # Ejemplo de la pantalla del packing visitado: 150 g de calidad y 62 g de condición en 1.000 g.
    r = evaluar({'muestra_g': 1000}, [('calidad', 150), ('condicion', 62)], {}, None)
    assert (r['defectos_calidad_pct'], r['defectos_condicion_pct'], r['sin_dano_pct']) == (Decimal('15.00'), Decimal('6.20'), Decimal('78.80'))


def test_muestra_invalida_y_gramos_excesivos():
    with pytest.raises(ValueError):
        evaluar({'muestra_g': 0}, [], {}, None)
    with pytest.raises(ValueError):
        evaluar({'muestra_g': 100}, [('calidad', 80), ('condicion', 30)], {}, None)


@pytest.mark.parametrize('param,valor,ok', [
    ('temperatura_c', '-5', True), ('temperatura_c', '45', True), ('temperatura_c', '45.1', False), ('temperatura_c', '-5.1', False),
    ('brix', '30', True), ('brix', '140', False), ('brix', '-1', False),
    ('bloom_pct', '100', True), ('bloom_pct', '150', False), ('bloom_pct', '-1', False),
    ('calibre_mm', '5', True), ('calibre_mm', '4.9', False), ('calibre_mm', '31', False),
    ('peso_fruto_g', '0.1', True), ('peso_fruto_g', '0.05', False), ('peso_fruto_g', '11', False),
    ('firmeza', '1000', True), ('firmeza', '5000', False),
])
def test_limites_de_plausibilidad(param, valor, ok):
    """Atrapan errores de digitación: un valor imposible se rechaza aunque no haya rangos configurados."""
    if ok:
        evaluar({'muestra_g': 1000, param: valor}, [], {}, None)
    else:
        with pytest.raises(ValueError, match='fuera de lo posible'):
            evaluar({'muestra_g': 1000, param: valor}, [], {}, None)


def test_muestra_maxima_y_gramos_negativos():
    evaluar({'muestra_g': 100000}, [], {}, None)
    with pytest.raises(ValueError):
        evaluar({'muestra_g': 100001}, [], {}, None)
    with pytest.raises(ValueError, match='negativos'):
        evaluar({'muestra_g': 1000}, [('calidad', -50), ('condicion', 80)], {}, None)


def test_rango_y_mercado_a_la_vez_separan_alertas_y_motivos():
    """Brix bajo (alerta de rango) y calibre bajo el mínimo (motivo de objeción): se informan por separado."""
    r = evaluar({'muestra_g': 1000, 'brix': '9', 'calibre_mm': '13'}, [], RANGOS, CHINA)
    assert r['resultado'] == 'OBJETADO' and r['fuera_de_rango']
    assert [a['tipo'] for a in r['alertas']].count('rango') >= 1
    assert [a['tipo'] for a in r['alertas']].count('mercado') == 1
    assert any('Calibre 13' in a['mensaje'] for a in r['alertas'] if a['tipo'] == 'mercado')


def test_solo_alerta_de_rango_no_objeta():
    r = evaluar({'muestra_g': 1000, 'brix': '9', 'calibre_mm': '15'}, [], RANGOS, CHINA)
    assert r['resultado'] == 'APROBADO' and r['fuera_de_rango']
    assert {a['tipo'] for a in r['alertas']} == {'rango'}


def test_varios_motivos_de_objecion_juntos():
    """Calidad 6 % (tope 5), condición 4 % (tope 3), total 10 % (tope 7) y calibre bajo: cuatro motivos."""
    r = evaluar({'muestra_g': 1000, 'calibre_mm': '13'}, [('calidad', 60), ('condicion', 40)], {}, CHINA)
    motivos = [a['mensaje'] for a in r['alertas'] if a['tipo'] == 'mercado']
    assert r['resultado'] == 'OBJETADO' and len(motivos) == 4


def test_sin_destino_no_hay_motivos_ni_objecion():
    r = evaluar({'muestra_g': 1000, 'calibre_mm': '13'}, [('calidad', 600)], {}, None)
    assert r['resultado'] == 'APROBADO' and not r['alertas']


def test_en_el_limite_de_cada_tolerancia_no_objeta():
    r = evaluar({'muestra_g': 1000, 'calibre_mm': '14'}, [('calidad', 40), ('condicion', 30)], {}, CHINA)
    assert r['resultado'] == 'APROBADO' and not r['alertas']
