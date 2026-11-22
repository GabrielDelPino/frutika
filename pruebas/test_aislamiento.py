"""KPI-07: ningún registro de otro cliente aparece, ni por la API ni consultando la base sin cliente fijado."""
import pytest
from django.db import connection, transaction
from rest_framework.test import APIClient
from calidad.models import Inspeccion
from calidad.sync import sincronizar
from core.rls import fijar_cliente
from .conftest import registro


def cliente_api(u):
    c = APIClient(); c.force_authenticate(u); return c


@pytest.mark.django_db(transaction=True)
def test_aislamiento_api_y_base(dos_clientes):
    a, b = dos_clientes
    with transaction.atomic():
        fijar_cliente(a['cliente'].id); sincronizar(a['usuarios']['operario'], [registro(a, f'A{i}') for i in range(5)], 'ta')
    with transaction.atomic():
        fijar_cliente(b['cliente'].id); sincronizar(b['usuarios']['operario'], [registro(b, f'B{i}') for i in range(3)], 'tb')
    with connection.cursor() as c:
        c.execute('SELECT count(*) FROM calidad_inspeccion')
        assert c.fetchone()[0] == 0, 'Sin cliente fijado la base no debe devolver filas'
    ra = cliente_api(a['usuarios']['supervisor']).get('/api/conciliacion/')
    rb = cliente_api(b['usuarios']['supervisor']).get('/api/conciliacion/')
    assert ra.status_code == rb.status_code == 200
    assert {x['lote'] for x in ra.json()} == {f'A{i}' for i in range(5)}
    assert {x['lote'] for x in rb.json()} == {f'B{i}' for i in range(3)}


@pytest.mark.django_db(transaction=True)
def test_no_se_puede_escribir_en_otro_cliente(dos_clientes):
    a, b = dos_clientes
    with transaction.atomic():
        fijar_cliente(a['cliente'].id)
        reg = registro(a, 'X1')
        reg['lote']['variedad_id'] = str(b['variedad'].id)  # variedad de otro cliente
        _, res = sincronizar(a['usuarios']['operario'], [reg], 'ta')
        assert res[0]['estado'] == 'rechazado'
        reg2 = registro(a, 'X2', mercado_id=str(b['mercado'].id))
        _, res = sincronizar(a['usuarios']['operario'], [reg2], 'ta')
        assert res[0]['estado'] == 'rechazado'
        assert Inspeccion.objects.count() == 0


@pytest.mark.django_db(transaction=True)
def test_panel_no_muestra_detalle_ajeno(dos_clientes, client):
    a, b = dos_clientes
    with transaction.atomic():
        fijar_cliente(b['cliente'].id)
        _, res = sincronizar(b['usuarios']['operario'], [registro(b, 'B9')], 'tb')
    client.force_login(a['usuarios']['supervisor'])
    assert client.get(f"/panel/inspecciones/{res[0]['id']}/").status_code == 404


@pytest.mark.django_db
@pytest.mark.parametrize('rol,ruta,esperado', [
    ('operario', '/panel/', 403), ('gerente', '/panel/', 200), ('gerente', '/panel/rangos/', 403),
    ('administrador', '/panel/rangos/', 200), ('supervisor', '/panel/rangos/', 403),
])
def test_permisos_por_rol(dos_clientes, client, rol, ruta, esperado):
    a, _ = dos_clientes
    client.force_login(a['usuarios'][rol])
    assert client.get(ruta).status_code == esperado
