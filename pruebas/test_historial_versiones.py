"""Historial de versiones del detalle: se muestra «antes → después» con nombres, no datos crudos del sistema."""
import pytest
from calidad.models import TipoDefecto
from core.rls import fijar_cliente
from .conftest import registro
from .test_concurrencia_panel import corregir_en_panel
from .test_recepcion import api


@pytest.mark.django_db
def test_el_historial_muestra_antes_y_despues_con_nombres(dos_clientes, client):
    a, _ = dos_clientes
    reg = registro(a, lote='H1')
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [reg]}, format='json')
    fijar_cliente(a['cliente'].id)
    tipo = a['calidad']
    corregir_en_panel(client, a, reg['id'], 'Error de digitación', brix='14', **{f'def_{tipo.id}': '5'})
    r = client.get(f'/panel/inspecciones/{reg["id"]}/')
    t = r.content.decode()
    assert 'Cambios (antes → después)' in t
    assert 'Brix: 11 → 14' in t
    assert f'{tipo.codigo} {tipo.nombre}: 20 g → 5 g' in t
    assert "'defectos'" not in t and 'tipo_defecto_id' not in t   # ya no se vuelcan los datos crudos
    assert 'Error de digitación' in t


@pytest.mark.django_db
def test_una_correccion_solo_de_motivo_no_inventa_cambios(dos_clientes, client):
    a, _ = dos_clientes
    reg = registro(a, lote='H2')
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [reg]}, format='json')
    fijar_cliente(a['cliente'].id)
    corregir_en_panel(client, a, reg['id'], 'Solo observación', observaciones='Revisada')
    t = client.get(f'/panel/inspecciones/{reg["id"]}/').content.decode()
    assert 'Observaciones: — → Revisada' in t
