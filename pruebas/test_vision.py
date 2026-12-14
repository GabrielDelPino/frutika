"""Spec 005: registro de la sugerencia de madurez hecha en el dispositivo (lado servidor)."""
import copy
import re
from decimal import Decimal
import pytest
from django.db import connection, transaction
from django.utils import timezone
from rest_framework.test import APIClient
from calidad.models import Inspeccion, SugerenciaVision
from calidad.sync import sincronizar
from core.rls import fijar_cliente
from .conftest import registro


def sugerencia(**cambios):
    s = {'version_modelo': 'frutika-det-v1', 'piso': 0.25, 'umbral': 0.725, 'n_maduro': 40, 'n_rojo': 6, 'n_verde': 2,
         'n_revisar': 12, 'c01_sugerido_g': 100, 'c02_sugerido_g': 33.3, 'c01_final_g': 100, 'c02_final_g': 33.3,
         'decision': 'aceptada', 'ms': 1450, 'creada_en': timezone.now().isoformat()}
    s.update(cambios)
    return s


@pytest.fixture
def a(dos_clientes):
    a, _ = dos_clientes
    fijar_cliente(a['cliente'].id)
    return a


@pytest.mark.django_db
def test_guarda_sugerencia_con_la_inspeccion(a):
    """RF-005-05: la sugerencia queda ligada a la inspección con versión, umbral, conteos, decisión y tiempo."""
    reg = registro(a); reg['sugerencia_vision'] = sugerencia()
    _, r = sincronizar(a['usuarios']['operario'], [reg], 't1')
    assert r[0]['estado'] == 'creado'
    s = SugerenciaVision.objects.get(inspeccion_id=reg['id'])
    assert (s.version_modelo, s.umbral, s.piso, s.decision, s.ms) == ('frutika-det-v1', Decimal('0.725'), Decimal('0.250'), 'aceptada', 1450)
    assert (s.n_maduro, s.n_rojo, s.n_verde, s.n_revisar) == (40, 6, 2, 12)
    assert s.c02_sugerido_g == Decimal('33.30') and s.cliente_id == a['cliente'].id


@pytest.mark.django_db
def test_reenvio_no_duplica_y_actualiza(a):
    """RF-005-07: reenviar la misma inspección deja una sola sugerencia; una edición posterior la actualiza."""
    reg = registro(a); reg['sugerencia_vision'] = sugerencia()
    sincronizar(a['usuarios']['operario'], [reg], 't1')
    sincronizar(a['usuarios']['operario'], [reg], 't1')
    assert SugerenciaVision.objects.count() == 1
    reg2 = copy.deepcopy(reg); reg2['sugerencia_vision']['decision'] = 'corregida'; reg2['sugerencia_vision']['c01_final_g'] = 80
    _, r = sincronizar(a['usuarios']['operario'], [reg2], 't1')
    assert r[0]['estado'] == 'sin_cambios'
    s = SugerenciaVision.objects.get()
    assert s.decision == 'corregida' and s.c01_final_g == Decimal('80.00')


@pytest.mark.django_db
@pytest.mark.parametrize('malo', [
    {'decision': 'otra'}, {'umbral': 1.5}, {'n_rojo': -1}, {'c01_final_g': -3}, {'version_modelo': ''},
    {'piso': 'abc'}, {'ms': 'x'}, {'version_modelo': 'v' * 41},
])
def test_sugerencia_invalida_se_descarta_sin_rechazar(a, malo):
    """Una sugerencia mal formada no impide guardar la inspección (es auditoría, no un dato de calidad)."""
    reg = registro(a); reg['sugerencia_vision'] = sugerencia(**malo)
    _, r = sincronizar(a['usuarios']['operario'], [reg], 't1')
    assert r[0]['estado'] == 'creado'
    assert Inspeccion.objects.filter(id=reg['id']).exists() and not SugerenciaVision.objects.exists()


@pytest.mark.django_db
def test_sin_sugerencia_sigue_igual(a):
    """Compatibilidad: una tablet con la versión anterior no envía el campo y todo funciona como antes."""
    _, r = sincronizar(a['usuarios']['operario'], [registro(a)], 't1')
    assert r[0]['estado'] == 'creado' and not SugerenciaVision.objects.exists()


@pytest.mark.django_db
def test_resultado_usa_lo_confirmado(a):
    """RF-005-06: la sugerencia dice 0 g de rojos, pero la persona confirma 80 g (8 %, sobre la tolerancia de 5 %)."""
    reg = registro(a)
    reg['defectos'] = [{'tipo_defecto_id': str(a['calidad'].id), 'gramos': 80}]
    reg['sugerencia_vision'] = sugerencia(n_rojo=0, c01_sugerido_g=0, c01_final_g=80, decision='corregida')
    _, r = sincronizar(a['usuarios']['operario'], [reg], 't1')
    assert r[0]['resultado'] == 'OBJETADO'


@pytest.mark.django_db(transaction=True)
def test_aislamiento_por_cliente(dos_clientes):
    """RLS: la sugerencia de un cliente no se ve con otro cliente ni sin cliente fijado."""
    a, b = dos_clientes
    reg = registro(a); reg['sugerencia_vision'] = sugerencia()
    with transaction.atomic():
        fijar_cliente(a['cliente'].id); sincronizar(a['usuarios']['operario'], [reg], 'ta')
    with transaction.atomic():
        fijar_cliente(b['cliente'].id)
        assert SugerenciaVision.objects.count() == 0
    with connection.cursor() as c:
        c.execute('SELECT count(*) FROM calidad_sugerenciavision')
        assert c.fetchone()[0] == 0
    with transaction.atomic():
        fijar_cliente(a['cliente'].id)
        assert SugerenciaVision.objects.count() == 1


@pytest.mark.django_db
def test_llega_por_la_api(a):
    """El campo opcional viaja por el endpoint de sincronización de la tablet."""
    api = APIClient(); api.force_authenticate(a['usuarios']['operario'])
    reg = registro(a); reg['sugerencia_vision'] = sugerencia(decision='ignorada')
    r = api.post('/api/sync/', {'registros': [reg], 'dispositivo': 't1'}, format='json')
    assert r.status_code == 200, r.content
    assert SugerenciaVision.objects.get(inspeccion_id=reg['id']).decision == 'ignorada'


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize('rol,esperado', [('supervisor', 200), ('gerente', 200), ('administrador', 200), ('operario', 403)])
def test_panel_muestra_sugerido_frente_a_confirmado(dos_clientes, client, rol, esperado):
    """RF-005-10: el detalle muestra lo sugerido, lo confirmado, la decisión y la versión; el operario no entra al panel."""
    a, _ = dos_clientes
    reg = registro(a); reg['sugerencia_vision'] = sugerencia(c02_final_g=40, decision='corregida')
    with transaction.atomic():
        fijar_cliente(a['cliente'].id); sincronizar(a['usuarios']['operario'], [reg], 'ta')
    client.force_login(a['usuarios'][rol])
    r = client.get(f"/panel/inspecciones/{reg['id']}/")
    assert r.status_code == esperado
    if esperado == 200:
        html = r.content.decode()
        assert 'Sugerencia de madurez' in html and 'frutika-det-v1' in html and 'Corregida' in html
        assert re.search(r'33[.,]30 g', html) and re.search(r'40[.,]00 g', html)


@pytest.mark.django_db(transaction=True)
def test_panel_sin_sugerencia(dos_clientes, client):
    a, _ = dos_clientes
    reg = registro(a)
    with transaction.atomic():
        fijar_cliente(a['cliente'].id); sincronizar(a['usuarios']['operario'], [reg], 'ta')
    client.force_login(a['usuarios']['supervisor'])
    assert 'valores registrados a mano' in client.get(f"/panel/inspecciones/{reg['id']}/").content.decode()
