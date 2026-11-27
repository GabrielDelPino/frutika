"""PR-04b (KPI-03): el mismo registro se edita en la tablet sin red y en el panel del supervisor.

Una tablet solo edita las inspecciones que ella creó, por lo que la edición concurrente real ocurre entre la tablet
(sin conexión) y la corrección del supervisor en el panel. Regla: por cada campo gana la hora de edición más reciente
(la que registró la tablet al guardar o la del servidor al corregir en el panel); el valor que pierde no se borra:
queda en la tabla de conflictos y la versión anterior en el historial.
"""
import copy
from datetime import timedelta
import pytest
from django.utils import timezone
from calidad.models import Conflicto, Inspeccion, VersionInspeccion
from calidad.sync import NUMERICOS, sincronizar
from core.rls import fijar_cliente
from .conftest import registro


@pytest.fixture
def a(dos_clientes):
    a, _ = dos_clientes
    fijar_cliente(a['cliente'].id)
    return a


def corregir_en_panel(client, a, insp_id, motivo, **cambios):
    """El supervisor corrige en el panel: envía el formulario completo con los valores actuales y los cambios."""
    i = Inspeccion.objects.get(id=insp_id)
    datos = {k: ('' if getattr(i, k) is None else str(getattr(i, k))) for k in NUMERICOS}
    datos.update({'mercado_id': str(i.mercado_id or ''), 'observaciones': i.observaciones, 'motivo': motivo})
    for d in i.defectos.all():
        datos[f'def_{d.tipo_defecto_id}'] = str(d.gramos)
    datos.update({k: str(v) for k, v in cambios.items()})
    client.force_login(a['usuarios']['supervisor'])
    r = client.post(f'/panel/inspecciones/{insp_id}/corregir/', datos)
    assert r.status_code == 302, 'La corrección se guardó y redirige al detalle'
    fijar_cliente(a['cliente'].id)


@pytest.mark.django_db
def test_panel_corrige_despues_de_la_edicion_sin_red(a, client):
    """La tablet edita el brix sin red; luego el supervisor corrige el mismo campo en el panel; la tablet sincroniza al final."""
    reg = registro(a)
    sincronizar(a['usuarios']['operario'], [reg], 't1')                       # versión 1, ya en el servidor
    tablet = copy.deepcopy(reg)
    tablet['valores']['brix'] = 12                                            # edición sin red, hora de la tablet
    tablet['campos_ts'] = {'brix': timezone.now().isoformat()}                # antes de la corrección del panel
    corregir_en_panel(client, a, reg['id'], 'Brix medido de nuevo en laboratorio', brix='14')   # versión 2
    _, r = sincronizar(a['usuarios']['operario'], [tablet], 't1')             # vuelve la red
    i = Inspeccion.objects.get(id=reg['id'])
    assert r[0]['estado'] == 'conflicto' and i.brix == 14, 'Gana el panel: su edición es más reciente'
    c = Conflicto.objects.get(inspeccion=i)
    assert (c.campo, c.valor_servidor, c.valor_recibido, c.ganador) == ('brix', '14.00', '12.00', 'servidor')
    assert i.version_actual == 2 and VersionInspeccion.objects.filter(inspeccion=i).count() == 1
    _, r2 = sincronizar(a['usuarios']['operario'], [tablet], 't1')            # confirmación perdida: reenvío
    assert r2[0]['estado'] == 'conflicto' and Inspeccion.objects.get(id=reg['id']).version_actual == 2, 'El reenvío no cambia nada'


@pytest.mark.django_db
def test_tablet_edita_despues_de_la_correccion(a, client):
    """El supervisor corrige primero; la tablet, sin red, edita el mismo campo más tarde y gana al sincronizar."""
    reg = registro(a)
    sincronizar(a['usuarios']['operario'], [reg], 't1')
    corregir_en_panel(client, a, reg['id'], 'Ajuste del supervisor', brix='14')
    tablet = copy.deepcopy(reg)
    tablet['valores']['brix'] = 13
    tablet['campos_ts'] = {'brix': (timezone.now() + timedelta(seconds=30)).isoformat()}
    _, r = sincronizar(a['usuarios']['operario'], [tablet], 't1')
    i = Inspeccion.objects.get(id=reg['id'])
    assert r[0]['estado'] == 'conflicto' and i.brix == 13 and i.version_actual == 3
    c = Conflicto.objects.get(inspeccion=i)
    assert (c.valor_servidor, c.valor_recibido, c.ganador) == ('14.00', '13.00', 'recibido')
    assert set(VersionInspeccion.objects.filter(inspeccion=i).values_list('numero', flat=True)) == {1, 2}, \
        'Las versiones 1 (original) y 2 (panel) quedan en el historial'


@pytest.mark.django_db
def test_campos_distintos_tablet_y_panel_se_conservan(a, client):
    """La tablet cambia la temperatura sin red y el panel corrige el brix: se conservan ambos cambios, sin conflicto."""
    reg = registro(a)
    sincronizar(a['usuarios']['operario'], [reg], 't1')
    tablet = copy.deepcopy(reg)
    tablet['valores']['temperatura_c'] = 5
    tablet['campos_ts'] = {'temperatura_c': timezone.now().isoformat()}
    corregir_en_panel(client, a, reg['id'], 'Corrección de brix', brix='14')
    _, r = sincronizar(a['usuarios']['operario'], [tablet], 't1')
    i = Inspeccion.objects.get(id=reg['id'])
    assert r[0]['estado'] == 'actualizado' and (i.brix, i.temperatura_c) == (14, 5)
    assert not Conflicto.objects.filter(inspeccion=i).exists() and i.version_actual == 3
