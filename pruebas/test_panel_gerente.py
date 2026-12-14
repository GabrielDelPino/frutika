"""Inicio del gerente (spec 006, R12): fruta recibida, aprobación, defectos frecuentes y filtros."""
from .conftest import registro
from .test_recepcion import api, enviar, recepcion


def cargar(a):
    """Dos lotes recibidos (de dos productores, 1.000 y 500 kg); el de Los Aromos con una inspección aprobada y una objetada."""
    enviar(a, 'recepcionista', recepcion(a, 'G1', peso_kg='1000', productor='Fundo Los Aromos'),
           recepcion(a, 'G2', peso_kg='500', productor='Fundo El Sauce'))
    buena = registro(a, lote='G1')
    mala = registro(a, lote='G1')
    mala['defectos'] = [{'tipo_defecto_id': str(a['calidad'].id), 'gramos': 900}]
    otra = registro(a, lote='G2')
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [buena, mala, otra]}, format='json')


def inicio(client, a, rol='gerente', query=''):
    client.force_login(a['usuarios'][rol])
    r = client.get('/panel/' + query)
    assert r.status_code == 200
    return r.content.decode()


def test_gerente_ve_su_resumen_y_el_supervisor_el_del_dia(dos_clientes, client):
    a, _ = dos_clientes
    assert 'Resumen gerencial' in inicio(client, a)
    assert 'Control operativo de calidad' in inicio(client, a, 'supervisor')


def test_totales_de_fruta_recibida_y_aprobacion(dos_clientes, client):
    a, _ = dos_clientes
    cargar(a)
    html = inicio(client, a)
    assert '1.500 kg' in html                       # 1.000 + 500
    assert 'Lotes recibidos' in html
    ctx = client.get('/panel/').context
    assert ctx['n_lotes'] == 2 and ctx['total'] == 3 and ctx['objetadas'] == 1 and ctx['pct_aprob'] == 67


def test_defectos_frecuentes_como_porcentaje_de_la_fruta_inspeccionada(dos_clientes, client):
    a, _ = dos_clientes
    cargar(a)
    inicio(client, a)
    d = client.get('/panel/').context['defectos']
    assert len(d) == 1 and d[0]['pct'] == 31.3     # (20 + 900 + 20) g sobre 3.000 g de muestra


def test_filtro_por_productor_variedad_y_fecha(dos_clientes, client):
    a, _ = dos_clientes
    cargar(a)
    inicio(client, a, query='?productor=sauce')
    c = client.get('/panel/?productor=sauce').context
    assert c['n_lotes'] == 1 and c['total'] == 1 and c['kilos'] == '500' and c['pct_aprob'] == 100
    c = client.get('/panel/?productor=aromos').context
    assert c['total'] == 2 and c['pct_aprob'] == 50
    assert client.get(f"/panel/?variedad={a['variedad'].id}").context['total'] == 3
    assert client.get('/panel/?desde=2999-01-01').context['total'] == 0
    assert client.get('/panel/?hasta=2000-01-01').context['n_lotes'] == 0


def test_productores_con_mas_objetadas_primero(dos_clientes, client):
    a, _ = dos_clientes
    cargar(a)
    inicio(client, a)
    p = client.get('/panel/').context['productores']
    assert [x['nombre'] for x in p] == ['Fundo Los Aromos', 'Fundo El Sauce'] and p[0]['pct'] == 50 and p[1]['pct'] == 0


def test_fecha_invalida_se_ignora_y_sin_datos_no_falla(dos_clientes, client):
    a, _ = dos_clientes
    html = inicio(client, a, query='?desde=no-es-fecha&hasta=31-31-2026')
    assert 'Resumen gerencial' in html and '—' in html     # sin inspecciones: no hay porcentaje de aprobación


def test_no_mezcla_datos_de_otro_cliente(dos_clientes, client):
    a, b = dos_clientes
    enviar(b, 'recepcionista', recepcion(b, 'AJENO', peso_kg='9999', productor='Fundo Ajeno'))
    cargar(a)
    html = inicio(client, a)
    assert 'Fundo Ajeno' not in html and '9.999' not in html and client.get('/panel/').context['n_lotes'] == 2


def test_tarjetas_separan_inspecciones_realizadas_de_la_tasa_y_cuentan_alertas(dos_clientes, client):
    a, _ = dos_clientes
    cargar(a)
    html = inicio(client, a)
    assert 'Inspecciones realizadas' in html and 'Tasa de aprobación de inspecciones' in html
    c = client.get('/panel/').context
    assert c['total'] == 3 and 'alertas_pend' in c and c['alertas_pend'] >= 0


def test_productor_enlaza_a_sus_inspecciones_objetadas(dos_clientes, client):
    a, _ = dos_clientes
    cargar(a)
    html = inicio(client, a)
    assert '/panel/inspecciones/?productor=Fundo%20Los%20Aromos&amp;resultado=OBJETADO' in html
    lista = client.get('/panel/inspecciones/?productor=Fundo%20Los%20Aromos&resultado=OBJETADO').context['inspecciones']
    assert len(lista) == 1


def test_demo_completa_recepcion_de_los_lotes_y_es_repetible(dos_clientes):
    from calidad.models import Lote
    from core.management.commands.cargar_demo import completar_recepcion
    from core.rls import fijar_cliente
    a, _ = dos_clientes
    api(a['usuarios']['operario']).post('/api/sync/', {'registros': [registro(a, lote='D1'), registro(a, lote='D2')]}, format='json')
    fijar_cliente(a['cliente'].id)
    assert completar_recepcion(a['usuarios']['recepcionista']) == 2
    l = Lote.objects.get(codigo='D1')
    assert l.peso_kg > 0 and l.bins > 0 and l.cuartel and l.recibido_en and l.recibido_por_id
    assert completar_recepcion(a['usuarios']['recepcionista']) == 0   # no vuelve a tocar lotes ya recibidos
