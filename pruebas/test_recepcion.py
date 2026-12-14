"""Recepción de lotes (paso 1 del flujo): rol Recepcionista, endpoint idempotente, catálogo y vínculo con la inspección."""
import uuid
import pytest
from rest_framework.test import APIClient
from calidad.models import Lote
from core.rls import fijar_cliente
from .conftest import registro


def api(usuario):
    c = APIClient()
    c.force_authenticate(usuario)
    return c


def recepcion(cli, codigo='R100', **extra):
    d = {'codigo': codigo, 'variedad_id': str(cli['variedad'].id), 'productor': 'Fundo Los Aromos', 'csg': '12345',
         'guia_despacho': '9981', 'cuartel': 'C-4', 'peso_kg': '1250.5', 'bins': 52}
    d.update(extra)
    return d


def enviar(cli, rol, *recs):
    return api(cli['usuarios'][rol]).post('/api/recepciones/', {'recepciones': list(recs)}, format='json')


def test_permisos_por_rol(dos_clientes):
    a, _ = dos_clientes
    assert a['usuarios']['recepcionista'].puede('recibir') and not a['usuarios']['recepcionista'].puede('registrar')
    for rol in ['operario', 'supervisor', 'gerente', 'administrador']:
        assert not a['usuarios'][rol].puede('recibir')
    assert enviar(a, 'recepcionista', recepcion(a)).status_code == 200
    for rol in ['operario', 'supervisor', 'gerente', 'administrador']:
        assert enviar(a, rol, recepcion(a, 'R101')).status_code == 403


def test_recepcionista_no_registra_inspecciones_ni_entra_al_panel(dos_clientes, client):
    a, _ = dos_clientes
    r = api(a['usuarios']['recepcionista']).post('/api/sync/', {'registros': [registro(a)]}, format='json')
    assert r.status_code == 403
    client.force_login(a['usuarios']['recepcionista'])
    assert client.get('/panel/').status_code in (302, 403)
    assert 'Resumen' not in client.get('/panel/', follow=True).content.decode()


def test_recepcion_crea_lote_y_es_idempotente(dos_clientes):
    a, _ = dos_clientes
    r = enviar(a, 'recepcionista', recepcion(a)).json()['resultados'][0]
    assert r == {'codigo': 'R100', 'estado': 'creado'}
    assert enviar(a, 'recepcionista', recepcion(a)).json()['resultados'][0]['estado'] == 'sin_cambios'
    r = enviar(a, 'recepcionista', recepcion(a, peso_kg='1300')).json()['resultados'][0]
    assert r['estado'] == 'actualizado'
    fijar_cliente(a['cliente'].id)
    lotes = Lote.objects.filter(codigo='R100')
    assert lotes.count() == 1
    l = lotes.get()
    assert str(l.peso_kg) == '1300.00' and l.bins == 52 and l.cuartel == 'C-4' and l.recibido_por == a['usuarios']['recepcionista']


@pytest.mark.parametrize('malo', [{'peso_kg': '-5'}, {'peso_kg': 'abc'}, {'bins': 0}, {'bins': 'x'}, {'peso_kg': '99999999'},
                                  {'variedad_id': str(uuid.uuid4())}, {'codigo': '  '}])
def test_recepcion_rechaza_datos_invalidos(dos_clientes, malo):
    a, _ = dos_clientes
    r = enviar(a, 'recepcionista', recepcion(a, **malo)).json()['resultados'][0]
    assert r['estado'] == 'rechazado' and r['motivo']


def test_recepcion_con_otra_variedad_en_lote_existente_se_rechaza(dos_clientes):
    a, _ = dos_clientes
    from calidad.models import Variedad
    fijar_cliente(a['cliente'].id)
    otra = Variedad.objects.create(cliente=a['cliente'], nombre='Duke')
    assert enviar(a, 'recepcionista', recepcion(a)).json()['resultados'][0]['estado'] == 'creado'
    r = enviar(a, 'recepcionista', recepcion(a, variedad_id=str(otra.id))).json()['resultados'][0]
    assert r['estado'] == 'rechazado' and 'variedad' in r['motivo']


def test_aislamiento_entre_clientes(dos_clientes):
    a, b = dos_clientes
    enviar(a, 'recepcionista', recepcion(a))
    lotes_b = api(b['usuarios']['operario']).get('/api/catalogo/').json()['lotes']
    assert lotes_b == []
    # el mismo código en el otro cliente es otro lote
    assert enviar(b, 'recepcionista', recepcion(b)).json()['resultados'][0]['estado'] == 'creado'


def test_catalogo_incluye_lotes_recibidos_para_operario_y_recepcionista(dos_clientes):
    a, _ = dos_clientes
    enviar(a, 'recepcionista', recepcion(a))
    for rol in ['operario', 'recepcionista']:
        lotes = api(a['usuarios'][rol]).get('/api/catalogo/').json()['lotes']
        assert [l['codigo'] for l in lotes] == ['R100'] and lotes[0]['peso_kg'] == '1250.50' and lotes[0]['bins'] == 52
    assert api(a['usuarios']['gerente']).get('/api/catalogo/').status_code == 403


def test_inspeccion_sobre_lote_recibido_conserva_datos_de_recepcion(dos_clientes):
    a, _ = dos_clientes
    enviar(a, 'recepcionista', recepcion(a))
    reg = registro(a, lote='R100')
    r = api(a['usuarios']['operario']).post('/api/sync/', {'registros': [reg]}, format='json').json()
    assert r['resultados'][0]['estado'] == 'creado'
    fijar_cliente(a['cliente'].id)
    assert Lote.objects.filter(codigo='R100').count() == 1
    l = Lote.objects.get(codigo='R100')
    assert l.guia_despacho == '9981' and str(l.peso_kg) == '1250.50' and l.productor == 'Fundo Los Aromos'


def test_la_recepcion_completa_un_lote_creado_antes_por_el_operario(dos_clientes):
    a, _ = dos_clientes
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [registro(a, lote='R100')]}, format='json')
    assert enviar(a, 'recepcionista', recepcion(a)).json()['resultados'][0]['estado'] == 'actualizado'
    fijar_cliente(a['cliente'].id)
    assert Lote.objects.get(codigo='R100').bins == 52


def test_panel_muestra_la_recepcion_en_trazabilidad(dos_clientes, client):
    a, _ = dos_clientes
    enviar(a, 'recepcionista', recepcion(a))
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [registro(a, lote='R100')]}, format='json')
    client.force_login(a['usuarios']['supervisor'])
    html = client.get('/panel/trazabilidad/?lote=R100').content.decode()
    assert '1250' in html and 'C-4' in html and '52 bins' in html

