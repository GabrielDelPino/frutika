"""Resumen del SAG por destino en el catálogo de la tablet (spec 004, T-004-07, RF-004-08)."""
import pytest
from django.core.management import call_command
from rest_framework.test import APIClient
from asistente.resumen import resumen_destino
from calidad.models import Mercado
from core.rls import fijar_cliente


@pytest.fixture
def requisitos(db):
    call_command('cargar_requisitos_sag', stdout=open('/dev/null', 'w'))


def catalogo(usuario):
    c = APIClient()
    c.force_authenticate(usuario)
    r = c.get('/api/catalogo/')
    assert r.status_code == 200
    return {m['nombre']: m for m in r.json()['mercados']}


def test_rf_004_08_el_catalogo_trae_inspeccion_etiqueta_y_plagas_del_destino(dos_clientes, requisitos):
    a, _ = dos_clientes                     # el destino de prueba se llama China
    m = catalogo(a['usuarios']['operario'])['China']
    r = m['requisitos_sag']
    assert r['pais'] == 'China' and r['fecha_consulta'] == '2026-12-07' and r['enlace'].startswith('https://')
    assert [b['titulo'] for b in r['bloques']] == ['Inspección', 'Etiquetado y envase', 'Plagas cuarentenarias']
    texto = {b['titulo']: b['texto'] for b in r['bloques']}
    assert 'con inspección' in texto['Inspección'] and "EXPORT TO THE PEOPLE'S REPUBLIC OF CHINA" in texto['Etiquetado y envase']
    assert texto['Plagas cuarentenarias'].startswith('El SAG lista 57 plagas cuarentenarias para China, entre ellas: Anguina funesta')
    assert 'ratifíquelos con el SAG' in r['aviso'] and 'Programa Origen' in r['fuente']


def test_el_resumen_de_plagas_no_lleva_la_lista_completa(requisitos):
    assert len(resumen_destino('Corea del Sur')['bloques'][-1]['texto']) < 400
    assert 'El SAG lista 71 plagas' in resumen_destino('Corea del Sur')['bloques'][-1]['texto']


def test_estados_unidos_incluye_la_regla_por_region_y_no_inventa_etiqueta(requisitos):
    r = resumen_destino('estados unidos')
    assert [b['titulo'] for b in r['bloques']] == ['Inspección', 'Región del huerto', 'Plagas cuarentenarias']
    assert 'Systems Approach' in r['bloques'][1]['texto'] and 'USDA' in r['fuente']


def test_destino_sin_ficha_queda_sin_resumen(dos_clientes, requisitos):
    a, _ = dos_clientes
    fijar_cliente(a['cliente'].id)
    Mercado.objects.filter(cliente=a['cliente']).update(nombre='Europa')
    assert catalogo(a['usuarios']['operario'])['Europa']['requisitos_sag'] is None
    assert resumen_destino('') is None and resumen_destino(None) is None


def test_pais_sag_tiene_prioridad_sobre_el_nombre_del_destino(dos_clientes, requisitos):
    a, _ = dos_clientes
    fijar_cliente(a['cliente'].id)
    Mercado.objects.filter(cliente=a['cliente']).update(nombre='Corea (Busan)', pais_sag='Corea del Sur')
    m = catalogo(a['usuarios']['operario'])['Corea (Busan)']
    assert m['requisitos_sag']['pais'] == 'Corea del Sur'


def test_sin_base_cargada_el_catalogo_sigue_funcionando(dos_clientes):
    a, _ = dos_clientes
    assert catalogo(a['usuarios']['operario'])['China']['requisitos_sag'] is None


def test_el_congelado_no_aparece_en_el_resumen(requisitos):
    from asistente.models import RequisitoSAG
    assert RequisitoSAG.objects.filter(condicion='congelado').exists()
    assert all('SIN INSPECCIÓN' not in b['texto'] for b in resumen_destino('Estados Unidos')['bloques'])
