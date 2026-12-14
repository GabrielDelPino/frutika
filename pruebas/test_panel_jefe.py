"""Inicio propio del jefe de calidad (administrador): resumen de cumplimiento y límites vigentes."""
import pytest


@pytest.mark.parametrize('rol,titulo', [('administrador', 'Panel del jefe de calidad'),
                                        ('supervisor', 'Control operativo de calidad'), ('gerente', 'Resumen gerencial')])
def test_inicio_segun_rol(dos_clientes, client, rol, titulo):
    a, _ = dos_clientes
    client.force_login(a['usuarios'][rol])
    r = client.get('/panel/')
    assert r.status_code == 200 and titulo in r.content.decode()


def test_inicio_jefe_muestra_rangos_y_mercados(dos_clientes, client):
    a, _ = dos_clientes
    client.force_login(a['usuarios']['administrador'])
    html = client.get('/panel/').content.decode()
    assert 'Legacy' in html and 'China' in html and 'Editar rangos' in html
