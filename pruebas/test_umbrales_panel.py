"""UC-18: el administrador configura los umbrales de alerta por variedad desde el panel."""
import pytest
from calidad.models import UmbralAlerta, Variedad
from core.rls import fijar_cliente

URL = '/panel/umbrales/'


def guardar(client, a, **campos):
    client.force_login(a['usuarios']['administrador'])
    return client.post(URL, {k: str(v) for k, v in campos.items()}, follow=True)


@pytest.mark.django_db
def test_muestra_el_umbral_actual_de_cada_variedad(dos_clientes, client):
    a, _ = dos_clientes
    client.force_login(a['usuarios']['administrador'])
    r = client.get(URL)
    t = r.content.decode()
    assert r.status_code == 200 and 'Legacy' in t and '15.00' in t and 'Umbrales de alerta' in t


@pytest.mark.django_db
def test_cambia_el_umbral_con_coma_decimal(dos_clientes, client):
    a, _ = dos_clientes
    v = a['variedad']
    t = guardar(client, a, **{f'umbral_{v.id}': '12,5', f'activo_{v.id}': 'on'}).content.decode()
    assert 'Umbrales de alerta guardados' in t
    fijar_cliente(a['cliente'].id)
    u = UmbralAlerta.objects.get(variedad=v)
    assert float(u.defectos_pct_max) == 12.5 and u.activo


@pytest.mark.django_db
def test_desactivar_conserva_el_valor(dos_clientes, client):
    a, _ = dos_clientes
    v = a['variedad']
    guardar(client, a, **{f'umbral_{v.id}': '15'})   # casilla sin marcar = desactivada
    fijar_cliente(a['cliente'].id)
    u = UmbralAlerta.objects.get(variedad=v)
    assert not u.activo and float(u.defectos_pct_max) == 15


@pytest.mark.django_db
@pytest.mark.parametrize('valor,mensaje', [('abc', '«abc» no es un número'), ('0', 'mayor que 0'), ('120', 'no superar 100'),
                                           ('-5', 'mayor que 0'), ('', 'escriba el porcentaje')])
def test_valores_invalidos_no_guardan_y_explican(dos_clientes, client, valor, mensaje):
    a, _ = dos_clientes
    v = a['variedad']
    t = guardar(client, a, **{f'umbral_{v.id}': valor, f'activo_{v.id}': 'on'}).content.decode()
    assert 'No se guardó' in t and mensaje in t
    fijar_cliente(a['cliente'].id)
    assert float(UmbralAlerta.objects.get(variedad=v).defectos_pct_max) == 15


@pytest.mark.django_db
def test_variedad_nueva_puede_recibir_umbral(dos_clientes, client):
    a, _ = dos_clientes
    fijar_cliente(a['cliente'].id)
    duke = Variedad.objects.create(cliente=a['cliente'], nombre='Duke')
    guardar(client, a, **{f'umbral_{duke.id}': '10', f'activo_{duke.id}': 'on', f'umbral_{a["variedad"].id}': '15', f'activo_{a["variedad"].id}': 'on'})
    fijar_cliente(a['cliente'].id)
    assert float(UmbralAlerta.objects.get(variedad=duke).defectos_pct_max) == 10


@pytest.mark.django_db
def test_no_modifica_umbrales_de_otro_cliente(dos_clientes, client):
    a, b = dos_clientes
    vb = b['variedad']
    guardar(client, a, **{f'umbral_{vb.id}': '1', f'activo_{vb.id}': 'on'})   # id de una variedad ajena: se ignora
    fijar_cliente(b['cliente'].id)
    assert float(UmbralAlerta.objects.get(variedad=vb).defectos_pct_max) == 15


@pytest.mark.django_db
@pytest.mark.parametrize('rol', ['recepcionista', 'operario', 'supervisor', 'gerente'])
def test_otros_roles_no_pueden_ver_ni_guardar(dos_clientes, client, rol):
    a, _ = dos_clientes
    client.force_login(a['usuarios'][rol])
    assert client.get(URL).status_code == 403
    assert client.post(URL, {f'umbral_{a["variedad"].id}': '1'}).status_code == 403
    fijar_cliente(a['cliente'].id)
    assert float(UmbralAlerta.objects.get(variedad=a['variedad']).defectos_pct_max) == 15


@pytest.mark.django_db
def test_sin_sesion_redirige_al_ingreso(client):
    assert client.get(URL).status_code == 302
