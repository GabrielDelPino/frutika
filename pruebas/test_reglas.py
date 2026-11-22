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
