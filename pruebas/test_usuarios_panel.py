"""UC-19: el administrador gestiona usuarios y roles de su packing desde el panel."""
import pytest
from core.models import Usuario

LISTA = '/panel/usuarios/'
NUEVO = '/panel/usuarios/nuevo/'
CLAVE = 'clave-prueba-123'


def admin(client, a):
    client.force_login(a['usuarios']['administrador'])


def editar(client, u, **campos):
    return client.post(f'{LISTA}{u.pk}/', {k: str(v) for k, v in campos.items()}, follow=True)


def datos(**extra):
    d = {'username': 'nuevo1', 'first_name': 'Ana', 'last_name': 'Pérez', 'email': 'ana@example.cl', 'rol': 'operario',
         'clave': 'una-clave-larga-9', 'clave2': 'una-clave-larga-9'}
    d.update(extra)
    return d


@pytest.mark.django_db
def test_lista_solo_los_usuarios_de_su_packing(dos_clientes, client):
    a, _ = dos_clientes
    admin(client, a)
    t = client.get(LISTA).content.decode()
    assert 'operario_a' in t and 'supervisor_a' in t and 'operario_b' not in t and 'Usuarios y roles' in t


@pytest.mark.django_db
@pytest.mark.parametrize('rol', ['recepcionista', 'operario', 'supervisor', 'gerente'])
def test_otros_roles_no_acceden_a_ninguna_pantalla_de_usuarios(dos_clientes, client, rol):
    a, _ = dos_clientes
    client.force_login(a['usuarios'][rol])
    objetivo = a['usuarios']['operario']
    for url in (LISTA, NUEVO, f'{LISTA}{objetivo.pk}/'):
        assert client.get(url).status_code == 403
    assert client.post(NUEVO, datos()).status_code == 403
    assert client.post(f'{LISTA}{objetivo.pk}/', {'rol': 'administrador', 'activo': 'on'}).status_code == 403
    objetivo.refresh_from_db()
    assert objetivo.rol == 'operario' and not Usuario.objects.filter(username='nuevo1').exists()


@pytest.mark.django_db
def test_crea_usuario_en_el_mismo_packing_y_puede_ingresar(dos_clientes, client):
    a, _ = dos_clientes
    admin(client, a)
    t = client.post(NUEVO, datos(rol='supervisor'), follow=True).content.decode()
    assert 'creado con el rol Supervisor de calidad' in t
    u = Usuario.objects.get(username='nuevo1')
    assert u.cliente_id == a['cliente'].id and u.rol == 'supervisor' and not u.is_staff and not u.is_superuser
    client.logout()
    assert client.login(username='nuevo1', password='una-clave-larga-9')
    assert client.get('/panel/inspecciones/').status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize('campo,valor,mensaje', [
    ('rol', 'superadmin', 'cinco roles'), ('clave2', 'otra', 'no coinciden'), ('clave', 'corta', 'demasiado corta'),
    ('username', '', 'required'), ('username', 'operario_a', 'already exists')])
def test_creacion_invalida_no_crea_y_explica(dos_clientes, client, campo, valor, mensaje):
    a, _ = dos_clientes
    admin(client, a)
    extra = {campo: valor}
    if campo == 'clave':
        extra['clave2'] = valor
    t = client.post(NUEVO, datos(**extra)).content.decode()
    assert 'No se creó' in t
    assert not Usuario.objects.filter(username='nuevo1').exists() or campo == 'username'


@pytest.mark.django_db
def test_cambia_el_rol_y_cambian_sus_permisos(dos_clientes, client):
    a, _ = dos_clientes
    op = a['usuarios']['operario']
    c2 = client.__class__()
    c2.force_login(op)
    assert c2.get('/panel/inspecciones/').status_code == 403   # operario: sin panel
    admin(client, a)
    t = editar(client, op, rol='supervisor', activo='on').content.decode()
    assert 'actualizado' in t and 'Supervisor de calidad' in t
    assert c2.get('/panel/inspecciones/').status_code == 200   # el cambio rige de inmediato
    editar(client, op, rol='recepcionista', activo='on')
    assert c2.get('/panel/inspecciones/').status_code == 403   # recepcionista: trabaja en la tablet, no en el panel


@pytest.mark.django_db
def test_desactivar_impide_ingresar_y_activar_lo_devuelve(dos_clientes, client):
    a, _ = dos_clientes
    op = a['usuarios']['operario']
    admin(client, a)
    editar(client, op, rol='operario')   # sin la casilla «activo»
    op.refresh_from_db()
    assert not op.is_active
    c2 = client.__class__()
    assert not c2.login(username=op.username, password=CLAVE)
    editar(client, op, rol='operario', activo='on')
    assert c2.login(username=op.username, password=CLAVE)


@pytest.mark.django_db
def test_desactivar_corta_la_sesion_y_el_token_de_la_tablet(dos_clientes, client):
    from rest_framework.authtoken.models import Token
    a, _ = dos_clientes
    op = a['usuarios']['operario']
    tok = Token.objects.create(user=op)
    admin(client, a)
    editar(client, op, rol='operario')
    r = client.__class__().get('/api/catalogo/', HTTP_AUTHORIZATION=f'Token {tok.key}')
    assert r.status_code in (401, 403)


@pytest.mark.django_db
def test_no_puede_cambiar_su_propio_rol_ni_desactivarse(dos_clientes, client):
    a, _ = dos_clientes
    yo = a['usuarios']['administrador']
    admin(client, a)
    t = editar(client, yo, rol='gerente', activo='on').content.decode()
    assert 'No se guardó' in t and 'propio rol' in t
    t = editar(client, yo, rol='administrador').content.decode()
    assert 'No se guardó' in t
    yo.refresh_from_db()
    assert yo.rol == 'administrador' and yo.is_active


@pytest.mark.django_db
def test_un_administrador_puede_degradar_a_otro_y_siempre_queda_uno(dos_clientes, client):
    a, _ = dos_clientes
    otro = Usuario(username='admin2_a', rol='administrador', cliente=a['cliente'])
    otro.set_password(CLAVE)
    otro.save()
    admin(client, a)
    assert 'actualizado' in editar(client, otro, rol='supervisor', activo='on').content.decode()
    assert Usuario.objects.filter(cliente=a['cliente'], rol='administrador', is_active=True).count() == 1   # quien administra
    c2 = client.__class__()
    c2.force_login(otro)
    assert c2.get(LISTA).status_code == 403   # el degradado ya no accede a la gestión de usuarios


@pytest.mark.django_db
def test_no_ve_ni_edita_usuarios_de_otro_packing(dos_clientes, client):
    a, b = dos_clientes
    ajeno = b['usuarios']['operario']
    admin(client, a)
    assert client.get(f'{LISTA}{ajeno.pk}/').status_code == 404
    assert client.post(f'{LISTA}{ajeno.pk}/', {'rol': 'administrador', 'activo': 'on'}).status_code == 404
    assert client.post(f'{LISTA}{ajeno.pk}/', {'accion': 'clave', 'clave': 'una-clave-larga-9', 'clave2': 'una-clave-larga-9'}).status_code == 404
    ajeno.refresh_from_db()
    assert ajeno.rol == 'operario' and ajeno.check_password(CLAVE)


@pytest.mark.django_db
def test_restablecer_contrasena(dos_clientes, client):
    a, _ = dos_clientes
    op = a['usuarios']['operario']
    admin(client, a)
    assert 'restablecida' in client.post(f'{LISTA}{op.pk}/', {'accion': 'clave', 'clave': 'nueva-clave-77', 'clave2': 'nueva-clave-77'}, follow=True).content.decode()
    c2 = client.__class__()
    assert c2.login(username=op.username, password='nueva-clave-77') and not client.__class__().login(username=op.username, password=CLAVE)
    t = client.post(f'{LISTA}{op.pk}/', {'accion': 'clave', 'clave': 'x', 'clave2': 'y'}, follow=True).content.decode()
    assert 'No se guardó' in t


@pytest.mark.django_db
def test_no_se_puede_asignar_un_rol_fuera_de_los_cinco(dos_clientes, client):
    a, _ = dos_clientes
    op = a['usuarios']['operario']
    admin(client, a)
    assert 'cinco roles' in editar(client, op, rol='dueno', activo='on').content.decode()
    op.refresh_from_db()
    assert op.rol == 'operario'


@pytest.mark.django_db
def test_menu_del_administrador_incluye_umbrales_y_usuarios(dos_clientes, client):
    a, _ = dos_clientes
    admin(client, a)
    t = client.get('/panel/').content.decode()
    assert '/panel/umbrales/' in t and '/panel/usuarios/' in t
    client.force_login(a['usuarios']['supervisor'])
    t = client.get('/panel/').content.decode()
    assert '/panel/umbrales/' not in t and '/panel/usuarios/' not in t
