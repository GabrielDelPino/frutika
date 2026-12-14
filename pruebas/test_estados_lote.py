"""Estados del lote (spec 006, R9): recibido, inspeccionado y revisado se calculan; el resultado de calidad va aparte."""
import pytest
from rest_framework.test import APIClient
from calidad import estados
from calidad.models import Inspeccion, Lote
from core.rls import fijar_cliente
from .conftest import registro
from .test_concurrencia_panel import corregir_en_panel
from .test_recepcion import api, enviar, recepcion


def estado(a, codigo):
    fijar_cliente(a['cliente'].id)
    return estados.estado_del_lote(Lote.objects.get(codigo=codigo))


def test_regla_de_estado():
    assert estados.estado_de(0, 0) == 'recibido'
    assert estados.estado_de(2, 0) == 'inspeccionado'
    assert estados.estado_de(2, 1) == 'revisado'


def test_lote_recibido_queda_pendiente_hasta_su_primera_inspeccion(dos_clientes):
    a, _ = dos_clientes
    enviar(a, 'recepcionista', recepcion(a, 'E1'))
    assert estado(a, 'E1') == 'recibido'
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [registro(a, lote='E1')]}, format='json')
    assert estado(a, 'E1') == 'inspeccionado'


def test_la_correccion_del_supervisor_deja_el_lote_revisado_y_no_cambia_el_resultado(dos_clientes, client):
    a, _ = dos_clientes
    reg = registro(a, lote='E2')
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [reg]}, format='json')
    fijar_cliente(a['cliente'].id)
    antes = Inspeccion.objects.get(id=reg['id']).resultado
    corregir_en_panel(client, a, reg['id'], 'Brix medido de nuevo', brix='14')
    assert estado(a, 'E2') == 'revisado'
    assert Inspeccion.objects.get(id=reg['id']).resultado == antes   # el estado no es el resultado


def test_catalogo_informa_el_estado_de_cada_lote_recibido(dos_clientes):
    a, _ = dos_clientes
    enviar(a, 'recepcionista', recepcion(a, 'E3'), recepcion(a, 'E4'))
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [registro(a, lote='E4')]}, format='json')
    lotes = {l['codigo']: l['estado'] for l in api(a['usuarios']['operario']).get('/api/catalogo/').json()['lotes']}
    assert lotes == {'E3': 'recibido', 'E4': 'inspeccionado'}


def test_panel_lista_lotes_con_estado_y_filtra(dos_clientes, client):
    a, _ = dos_clientes
    enviar(a, 'recepcionista', recepcion(a, 'E5'), recepcion(a, 'E6'))
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [registro(a, lote='E6')]}, format='json')
    client.force_login(a['usuarios']['gerente'])
    html = client.get('/panel/lotes/').content.decode()
    assert 'lote=E5"' in html and 'lote=E6"' in html and 'Pendiente de inspección' in html   # se busca el enlace: el token CSRF es aleatorio
    solo = client.get('/panel/lotes/?estado=recibido').content.decode()
    assert 'lote=E5"' in solo and 'lote=E6"' not in solo


def test_panel_de_lotes_no_mezcla_clientes_ni_abre_a_la_tablet(dos_clientes, client):
    a, b = dos_clientes
    enviar(b, 'recepcionista', recepcion(b, 'AJENO'))
    client.force_login(a['usuarios']['gerente'])
    assert 'lote=AJENO"' not in client.get('/panel/lotes/').content.decode()
    client.force_login(a['usuarios']['recepcionista'])
    assert client.get('/panel/lotes/').status_code in (302, 403)


def test_trazabilidad_muestra_el_estado(dos_clientes, client):
    a, _ = dos_clientes
    enviar(a, 'recepcionista', recepcion(a, 'E7'))
    client.force_login(a['usuarios']['supervisor'])
    assert 'Pendiente de inspección' in client.get('/panel/trazabilidad/?lote=E7').content.decode()


def test_detalle_del_panel_separa_motivos_del_objetado_de_las_alertas_de_rango(dos_clientes, client):
    a, _ = dos_clientes
    reg = registro(a, lote='E8')
    reg['valores']['brix'] = 9   # bajo el mínimo del rango: alerta
    reg['defectos'] = [{'tipo_defecto_id': str(a['calidad'].id), 'gramos': 900}]   # sobre la tolerancia: objetado
    r = api(a['usuarios']['operario']).post('/api/sync/', {'registros': [reg]}, format='json').json()
    assert r['resultados'][0]['estado'] == 'creado'
    client.force_login(a['usuarios']['supervisor'])
    html = client.get(f"/panel/inspecciones/{reg['id']}/").content.decode()
    assert 'Motivos del objetado' in html and 'Alertas de rango' in html
    assert html.index('Motivos del objetado') < html.index('Alertas de rango')
