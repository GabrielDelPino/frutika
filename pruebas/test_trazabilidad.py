"""PR-23 (003-R7): la consulta de un lote muestra su camino (productor, CSG, guía, inspecciones, fotos y versiones)
y lo exporta en CSV; un usuario de otro cliente no encuentra el lote."""
import csv
import io
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from calidad.models import Foto, Inspeccion
from calidad.sync import sincronizar
from core.rls import fijar_cliente
from .conftest import registro


@pytest.mark.django_db
def test_camino_del_lote_y_csv(dos_clientes, client):
    a, b = dos_clientes
    fijar_cliente(a['cliente'].id)
    regs = [registro(a, lote='T-100') for _ in range(2)]
    for r in regs:
        r['lote'].update({'productor': 'Agrícola Ñuble', 'csg': '81234', 'guia_despacho': '7788'})
    sincronizar(a['usuarios']['operario'], regs, 'tablet-1')
    regs[0]['valores']['brix'] = 13
    regs[0]['campos_ts'] = {'brix': '2099-01-01T00:00:00+00:00'}
    sincronizar(a['usuarios']['operario'], [regs[0]], 'tablet-1')          # versión 2 del primer registro
    i = Inspeccion.objects.get(id=regs[0]['id'])
    Foto.objects.create(id='11111111-1111-4111-8111-111111111111', inspeccion=i, cliente_id=a['cliente'].id,
                        archivo=SimpleUploadedFile('f.jpg', b'\xff\xd8\xff\xd9', content_type='image/jpeg'),
                        tomada_en=i.registrada_en, bytes=4)

    client.force_login(a['usuarios']['supervisor'])
    html = client.get('/panel/trazabilidad/?lote=t-100').content.decode()
    for esperado in ['T-100', 'Agrícola Ñuble', '81234', '7788', str(regs[0]['id'])[:8], str(regs[1]['id'])[:8]]:
        assert esperado in html, esperado

    r = client.get('/panel/trazabilidad/?lote=T-100&formato=csv')
    assert r['Content-Type'].startswith('text/csv')
    filas = list(csv.DictReader(io.StringIO(r.content.decode()), delimiter=';'))
    assert len(filas) == 2 and {f['productor'] for f in filas} == {'Agrícola Ñuble'} and {f['guia'] for f in filas} == {'7788'}
    por_id = {f['inspeccion']: f for f in filas}
    assert por_id[regs[0]['id']]['version'] == '2' and por_id[regs[0]['id']]['fotos'] == '1'
    assert por_id[regs[1]['id']]['version'] == '1' and por_id[regs[1]['id']]['fotos'] == '0'

    client.force_login(b['usuarios']['supervisor'])                         # otro cliente
    otro = client.get('/panel/trazabilidad/?lote=T-100&formato=csv')
    assert 'Agrícola Ñuble' not in otro.content.decode()


@pytest.mark.django_db
def test_csv_incluye_los_datos_de_recepcion_y_el_estado(dos_clientes, client):
    """El CSV trae lo mismo que la pantalla: cuartel, peso, bins, quién y cuándo recibió, y el estado del lote."""
    from .test_recepcion import enviar, recepcion
    from .test_concurrencia_panel import corregir_en_panel
    a, _ = dos_clientes
    enviar(a, 'recepcionista', recepcion(a, 'CSV1'))
    reg = registro(a, lote='CSV1')
    sincronizar(a['usuarios']['operario'], [reg], 'tablet-1')
    corregir_en_panel(client, a, reg['id'], 'Brix medido de nuevo', brix='14')
    client.force_login(a['usuarios']['supervisor'])
    r = client.get('/panel/trazabilidad/?lote=CSV1&formato=csv')
    filas = list(csv.DictReader(io.StringIO(r.content.decode()), delimiter=';'))
    assert len(filas) == 1
    f = filas[0]
    assert f['cuartel'] and f['peso_kg'] and f['bins'] and f['recibido_en'] and f['recibido_por']
    assert f['estado_lote'] == 'Con corrección del supervisor'
