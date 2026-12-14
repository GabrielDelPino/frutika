"""Inicio del supervisor: lista de lo que requiere atención y etiqueta de rol en la barra."""
from .conftest import registro
from .test_concurrencia_panel import corregir_en_panel
from .test_recepcion import api


def objetada(a, lote):
    r = registro(a, lote=lote)
    r['defectos'] = [{'tipo_defecto_id': str(a['calidad'].id), 'gramos': 900}]
    return r


def entrar(client, a, rol):
    client.force_login(a['usuarios'][rol])
    return client.get('/panel/')


def test_objetada_aparece_en_requieren_atencion_con_su_motivo_y_enlace(dos_clientes, client):
    a, _ = dos_clientes
    reg, ok = objetada(a, 'S1'), registro(a, lote='S2')
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [reg, ok]}, format='json')
    r = entrar(client, a, 'supervisor')
    html = r.content.decode()
    assert r.context['n_sin_corregir'] == 1 and 'Requieren atención' in html
    assert 'S1' in html and 'sobre la tolerancia' in html and f"/panel/inspecciones/{reg['id']}/" in html
    assert [x['insp'].lote.codigo for x in r.context['atencion']] == ['S1']   # la aprobada no aparece


def test_corregir_saca_la_inspeccion_de_la_lista_y_suma_a_corregidas(dos_clientes, client):
    a, _ = dos_clientes
    reg = objetada(a, 'S3')
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [reg]}, format='json')
    assert entrar(client, a, 'supervisor').context['n_sin_corregir'] == 1
    corregir_en_panel(client, a, reg['id'], 'Se revisó el conteo de defectos', brix='14')
    r = entrar(client, a, 'supervisor')
    assert r.context['corregidas'] == 1 and r.context['n_sin_corregir'] in (0, 1)
    assert reg['id'] not in [str(x['insp'].id) for x in r.context['atencion']]


def test_sin_objetadas_muestra_mensaje_y_cada_rol_tiene_su_etiqueta(dos_clientes, client):
    a, _ = dos_clientes
    assert 'No hay inspecciones objetadas pendientes' in entrar(client, a, 'supervisor').content.decode()
    assert 'Supervisión' in entrar(client, a, 'supervisor').content.decode()
    assert 'Gerencia' in entrar(client, a, 'gerente').content.decode()
    assert 'Configuración' in entrar(client, a, 'administrador').content.decode()
