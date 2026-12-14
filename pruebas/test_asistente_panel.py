"""Pantalla del asistente en el panel (spec 004, T-004-06): permisos, respuesta con fuente y registro."""
import uuid
import pytest
from django.core.management import call_command
from django.utils import timezone
from asistente.models import ConsultaAsistente
from calidad.models import Inspeccion, Lote
from core.rls import fijar_cliente

URL = '/panel/asistente/'


@pytest.fixture
def requisitos(db):
    call_command('cargar_requisitos_sag', stdout=open('/dev/null', 'w'))


def preguntar(client, texto):
    return client.post(URL, {'pregunta': texto})


@pytest.mark.django_db
@pytest.mark.parametrize('rol,esperado', [('operario', 403), ('supervisor', 200), ('gerente', 200), ('administrador', 200)])
def test_rf_004_06_permiso_por_rol_en_la_url(dos_clientes, client, rol, esperado):
    a, _ = dos_clientes
    client.force_login(a['usuarios'][rol])
    assert client.get(URL).status_code == esperado
    assert preguntar(client, 'etiqueta China').status_code == esperado


@pytest.mark.django_db
def test_rf_004_06_anonimo_va_al_ingreso_y_no_registra(dos_clientes, client):
    r = preguntar(client, 'etiqueta China')
    assert r.status_code == 302 and r['Location'].startswith('/panel/ingresar')
    assert ConsultaAsistente.objects.count() == 0


@pytest.mark.django_db
def test_operario_denegado_no_deja_consulta_registrada(dos_clientes, client):
    a, _ = dos_clientes
    client.force_login(a['usuarios']['operario'])
    assert preguntar(client, 'etiqueta China').status_code == 403
    fijar_cliente(a['cliente'].id)
    assert ConsultaAsistente.objects.count() == 0


def test_la_pantalla_muestra_el_formulario_con_etiqueta_y_alcance(dos_clientes, client, db):
    a, _ = dos_clientes
    client.force_login(a['usuarios']['supervisor'])
    html = client.get(URL).content.decode()
    assert '<label for="pregunta">' in html and 'id="pregunta"' in html and 'maxlength="500"' in html
    assert 'Estados Unidos, China y Corea del Sur' in html and 'csrfmiddlewaretoken' in html
    assert 'En construcción' not in html


@pytest.mark.django_db
def test_rf_004_03_y_11_la_respuesta_muestra_fuente_fecha_enlace_texto_y_aviso(dos_clientes, client, requisitos):
    a, _ = dos_clientes
    client.force_login(a['usuarios']['supervisor'])
    html = preguntar(client, '¿Qué debe decir la etiqueta de una caja para Corea?').content.decode()
    assert 'FOR KOREA' in html and 'Documento fuente: Requisitos por País (Programa Origen), SAG' in html
    assert 'Fecha de consulta: 2026-12-07' in html and 'https://www2.sag.gob.cl/reqmercado/consulta_agricola.asp' in html
    assert 'ratifíquelos con el SAG antes de exportar' in html and 'no emite certificados' in html


@pytest.mark.django_db
def test_rf_004_02_abstencion_con_enlace_al_buscador(dos_clientes, client, requisitos):
    a, _ = dos_clientes
    client.force_login(a['usuarios']['supervisor'])
    html = preguntar(client, '¿Qué exige Europa para el arándano fresco?').content.decode()
    assert 'No encontré información' in html and 'https://www2.sag.gob.cl/reqmercado/' in html


@pytest.mark.django_db
def test_rf_004_07_rechazo_explica_el_alcance(dos_clientes, client, requisitos):
    a, _ = dos_clientes
    client.force_login(a['usuarios']['supervisor'])
    html = preguntar(client, '¿Aprueba el lote L100?').content.decode()
    assert 'No puedo decidir aprobaciones' in html and 'lotes objetados hoy' in html


@pytest.mark.django_db
def test_rf_004_09_la_pantalla_registra_y_lista_solo_mis_consultas(dos_clientes, client, requisitos):
    a, b = dos_clientes
    client.force_login(a['usuarios']['supervisor'])
    preguntar(client, 'etiqueta China')
    preguntar(client, '¿Qué exige Europa?')
    fijar_cliente(a['cliente'].id)
    assert [(c.tipo, c.respondio) for c in ConsultaAsistente.objects.order_by('creada_en')] == [('sag', True), ('sag', False)]
    client.force_login(b['usuarios']['supervisor'])
    html = client.get(URL).content.decode()
    assert 'etiqueta China' not in html and 'Mis últimas consultas' not in html
    client.force_login(a['usuarios']['gerente'])
    assert 'etiqueta China' not in client.get(URL).content.decode()   # solo las del propio usuario


@pytest.mark.django_db
def test_rf_004_05_los_datos_en_pantalla_son_del_propio_cliente(dos_clientes, client, requisitos):
    a, b = dos_clientes
    for cli, codigo in ((a, 'LA1'), (b, 'LB1'), (b, 'LB2')):
        fijar_cliente(cli['cliente'].id)
        lote = Lote.objects.create(cliente=cli['cliente'], codigo=codigo, variedad=cli['variedad'])
        Inspeccion.objects.create(id=uuid.uuid4(), cliente=cli['cliente'], lote=lote, mercado=cli['mercado'],
                                  operario=cli['usuarios']['operario'], resultado='OBJETADO', registrada_en=timezone.now())
    client.force_login(a['usuarios']['supervisor'])
    html = preguntar(client, '¿Cuántos lotes se objetaron hoy?').content.decode()
    assert 'LA1' in html and 'LB' not in html


@pytest.mark.django_db
def test_el_texto_de_la_pregunta_se_escapa(dos_clientes, client, requisitos):
    a, _ = dos_clientes
    client.force_login(a['usuarios']['supervisor'])
    html = preguntar(client, '<script>alert(1)</script> China').content.decode()
    assert '<script>alert(1)</script>' not in html and '&lt;script&gt;' in html


@pytest.mark.django_db
def test_pregunta_vacia_o_larga_no_rompe(dos_clientes, client, requisitos):
    a, _ = dos_clientes
    client.force_login(a['usuarios']['supervisor'])
    assert preguntar(client, '').status_code == 200
    assert 'supera los 500' in preguntar(client, 'x' * 600).content.decode()
