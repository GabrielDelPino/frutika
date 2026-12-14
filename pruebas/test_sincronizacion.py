"""KPI-03 (lado servidor): reenviar no duplica, la fusión por campo conserva los cambios y los conflictos quedan registrados."""
import copy
from datetime import timedelta
import pytest
from django.utils import timezone
from calidad.models import Conflicto, Inspeccion, VersionInspeccion
from calidad.sync import sincronizar
from core.rls import fijar_cliente
from .conftest import registro


@pytest.fixture
def a(dos_clientes):
    a, _ = dos_clientes
    fijar_cliente(a['cliente'].id)
    return a


@pytest.mark.django_db
def test_reenvio_idempotente(a):
    regs = [registro(a, f'L{i}') for i in range(60)]
    _, r1 = sincronizar(a['usuarios']['operario'], regs, 't1')
    _, r2 = sincronizar(a['usuarios']['operario'], regs, 't1')       # confirmación perdida: la tablet reenvía todo
    _, r3 = sincronizar(a['usuarios']['operario'], regs[:30], 't1')
    assert [x['estado'] for x in r1] == ['creado'] * 60
    assert {x['estado'] for x in r2 + r3} == {'sin_cambios'}
    assert Inspeccion.objects.count() == 60


@pytest.mark.django_db
def test_edicion_posterior_crea_version(a):
    reg = registro(a)
    sincronizar(a['usuarios']['operario'], [reg], 't1')
    reg2 = copy.deepcopy(reg)
    reg2['valores']['brix'] = 9
    reg2['campos_ts'] = {'brix': (timezone.now() + timedelta(seconds=5)).isoformat()}
    _, r = sincronizar(a['usuarios']['operario'], [reg2], 't1')
    i = Inspeccion.objects.get(id=reg['id'])
    assert r[0]['estado'] == 'actualizado' and i.brix == 9 and i.version_actual == 2 and i.fuera_de_rango
    assert VersionInspeccion.objects.filter(inspeccion=i, numero=1).exists()


@pytest.mark.django_db
def test_fusion_por_campo_entre_dos_dispositivos(a):
    reg = registro(a)
    sincronizar(a['usuarios']['operario'], [reg], 't1')
    t = timezone.now()
    d1 = copy.deepcopy(reg); d1['valores']['brix'] = 13; d1['campos_ts'] = {'brix': (t + timedelta(seconds=1)).isoformat()}
    d2 = copy.deepcopy(reg); d2['valores']['temperatura_c'] = 5; d2['campos_ts'] = {'temperatura_c': (t + timedelta(seconds=2)).isoformat()}
    sincronizar(a['usuarios']['supervisor'], [d1], 't1')
    sincronizar(a['usuarios']['supervisor'], [d2], 't2')
    i = Inspeccion.objects.get(id=reg['id'])
    assert (i.brix, i.temperatura_c) == (13, 5), 'Cambios en campos distintos se conservan ambos'


@pytest.mark.django_db
def test_conflicto_mismo_campo_gana_el_mas_reciente(a):
    reg = registro(a)
    sincronizar(a['usuarios']['operario'], [reg], 't1')
    t = timezone.now()
    d1 = copy.deepcopy(reg); d1['valores']['brix'] = 13; d1['campos_ts'] = {'brix': (t + timedelta(seconds=10)).isoformat()}
    d2 = copy.deepcopy(reg); d2['valores']['brix'] = 12; d2['campos_ts'] = {'brix': (t + timedelta(seconds=5)).isoformat()}
    sincronizar(a['usuarios']['operario'], [d1], 't1')
    _, r = sincronizar(a['usuarios']['operario'], [d2], 't2')   # llega después, pero se editó antes
    i = Inspeccion.objects.get(id=reg['id'])
    assert r[0]['estado'] == 'conflicto' and i.brix == 13
    c = Conflicto.objects.get(inspeccion=i)
    assert (c.campo, c.ganador) == ('brix', 'servidor')


@pytest.mark.django_db
def test_rechazo_no_bloquea_el_resto(a):
    malo = registro(a, 'L9'); malo['defectos'] = [{'tipo_defecto_id': str(a['calidad'].id), 'gramos': 1200}]
    _, r = sincronizar(a['usuarios']['operario'], [registro(a, 'L1'), malo, registro(a, 'L2')], 't1')
    assert [x['estado'] for x in r] == ['creado', 'rechazado', 'creado']
    assert 'superan la muestra' in r[1]['motivo']


@pytest.mark.django_db
def test_valor_imposible_se_rechaza_y_no_bloquea_el_resto(a):
    malo = registro(a, 'L9'); malo['valores']['bloom_pct'] = 150
    _, r = sincronizar(a['usuarios']['operario'], [registro(a, 'L1'), malo], 't1')
    assert [x['estado'] for x in r] == ['creado', 'rechazado']
    assert 'fuera de lo posible' in r[1]['motivo']


@pytest.mark.django_db
def test_alerta_por_lote(a):
    regs = []
    for _ in range(3):
        x = registro(a, 'LX'); x['defectos'] = [{'tipo_defecto_id': str(a['condicion'].id), 'gramos': 200}]; regs.append(x)
    sincronizar(a['usuarios']['operario'], regs, 't1')
    from calidad.models import Alerta
    assert Alerta.objects.filter(lote__codigo='LX', estado='pendiente').count() == 1


@pytest.mark.django_db
def test_variedad_distinta_en_lote_existente_se_rechaza(a):
    from calidad.models import Variedad
    otra = Variedad.objects.create(cliente=a['cliente'], nombre='Duke')
    r1 = registro(a, 'L7')
    r2 = registro(a, 'L7'); r2['lote']['variedad_id'] = str(otra.id)
    _, r = sincronizar(a['usuarios']['operario'], [r1, r2], 't1')
    assert [x['estado'] for x in r] == ['creado', 'rechazado']
    assert 'es de la variedad Legacy' in r[1]['motivo']
