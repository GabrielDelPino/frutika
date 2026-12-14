"""Pruebas de los datos, el motor y las consultas del packing del asistente (spec 004, T-004-02 a T-004-05)."""
import json
import uuid
from datetime import date, timedelta
import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection, transaction
from django.utils import timezone
from asistente import datos_packing, motor
from asistente.management.commands.cargar_requisitos_sag import RUTA, cargar, validar
from asistente.models import ConsultaAsistente, RequisitoSAG
from calidad.models import Inspeccion, InspeccionDefecto, Lote
from core.rls import fijar_cliente


@pytest.fixture
def requisitos(db):
    call_command('cargar_requisitos_sag', stdout=open('/dev/null', 'w'))


def _inspeccion(cli, codigo, resultado, defectos=(), hace_dias=0, operario=None):
    fijar_cliente(cli['cliente'].id)
    lote, _ = Lote.objects.get_or_create(cliente=cli['cliente'], codigo=codigo, defaults={'variedad': cli['variedad']})
    i = Inspeccion.objects.create(
        id=uuid.uuid4(), cliente=cli['cliente'], lote=lote, mercado=cli['mercado'],
        operario=operario or cli['usuarios']['operario'], resultado=resultado,
        registrada_en=timezone.now() - timedelta(days=hace_dias))
    for tipo, g in defectos:
        InspeccionDefecto.objects.create(cliente=cli['cliente'], inspeccion=i, tipo_defecto=cli[tipo], gramos=g)
    return i


# ---------- Datos y carga (T-004-02, T-004-03) ----------
def test_el_archivo_de_datos_cumple_las_reglas_de_carga():
    filas = json.loads(RUTA.read_text(encoding='utf-8'))
    assert len(filas) == 27
    assert [e for n, f in enumerate(filas, 1) for e in validar(f, n)] == []
    assert {f['pais'] for f in filas} == {'Estados Unidos', 'China', 'Corea del Sur'}
    assert {f['fecha_consulta'] for f in filas} == {'2026-12-07'}
    assert [f for f in filas if f['condicion'] == 'congelado' and f['pais'] != 'Estados Unidos'] == []


def test_la_carga_es_idempotente(requisitos):
    assert RequisitoSAG.objects.count() == 27
    call_command('cargar_requisitos_sag', stdout=open('/dev/null', 'w'))
    assert RequisitoSAG.objects.count() == 27


@pytest.mark.parametrize('campo', ['fuente', 'fecha_consulta', 'enlace', 'texto'])
def test_rf_004_10_la_carga_rechaza_filas_sin_fuente_o_fecha(db, campo):
    fila = json.loads(RUTA.read_text(encoding='utf-8'))[0]
    fila[campo] = ''
    with pytest.raises(ValueError, match=campo):
        cargar([fila])
    assert RequisitoSAG.objects.count() == 0


def test_una_fila_invalida_impide_cargar_las_demas(db):
    filas = json.loads(RUTA.read_text(encoding='utf-8'))
    del filas[5]['fuente']
    with pytest.raises(ValueError):
        cargar(filas)
    assert RequisitoSAG.objects.count() == 0


def test_el_comando_informa_el_error_y_no_carga(db, tmp_path):
    fila = json.loads(RUTA.read_text(encoding='utf-8'))[0]
    fila['fuente'] = ''
    f = tmp_path / 'malo.json'
    f.write_text(json.dumps([fila]), encoding='utf-8')
    with pytest.raises(CommandError, match='No se cargó nada'):
        call_command('cargar_requisitos_sag', archivo=str(f))
    assert RequisitoSAG.objects.count() == 0


def test_la_base_de_datos_tambien_rechaza_una_fila_sin_fuente(db):
    from django.db import IntegrityError
    with pytest.raises(IntegrityError), transaction.atomic():
        RequisitoSAG.objects.create(pais='China', tema='plagas', titulo='x', texto='y', fuente='',
                                    enlace='https://www2.sag.gob.cl/', fecha_consulta=date(2026, 12, 7))


# ---------- Motor: requisitos del SAG (T-004-04) ----------
def test_rf_004_01_etiqueta_para_corea(requisitos):
    r = motor.responder_sag('¿Qué debe decir la etiqueta de una caja para Corea?')
    assert r.respondio and r.tipo == 'sag'
    texto = ' '.join(b['texto'] for b in r.bloques)
    assert 'CSG y CSP' in texto and 'FOR KOREA' in texto
    assert {b['titulo'] for b in r.bloques} == {'Corea del Sur, fresco: etiquetado y envase'}


def test_rf_004_01_inspeccion_para_estados_unidos_con_regla_por_region(requisitos):
    r = motor.responder_sag('¿Qué inspección necesita el arándano para Estados Unidos?')
    assert r.respondio
    assert 'inspección conjunta SAG/USDA o tratamiento cuarentenario' in r.bloques[0]['texto']
    r2 = motor.responder_sag('¿Qué regla hay por región del huerto para EE.UU.?')
    assert 'VI' in r2.bloques[0]['texto'] and 'Systems Approach' in r2.bloques[0]['texto']


def test_muestreo_china_y_corea(requisitos):
    assert '1 % con lote de 1.000 cajas' in motor.responder_sag('¿Cuántas cajas se muestrean para China?').bloques[0]['texto']
    assert 'raíz cúbica' in motor.responder_sag('muestreo para Corea del Sur').bloques[0]['texto']


def test_congelado_solo_para_estados_unidos(requisitos):
    r = motor.responder_sag('¿El arándano congelado a Estados Unidos necesita inspección?')
    assert r.respondio and 'SIN INSPECCIÓN' in r.bloques[0]['texto']
    assert any('fruta fresca' in a for a in r.avisos)
    assert not motor.responder_sag('¿Qué exige China para arándano congelado?').respondio


def test_rf_004_02_europa_se_abstiene_con_enlace(requisitos):
    r = motor.responder_sag('¿Qué exige Europa para el arándano fresco?')
    assert not r.respondio and r.tipo == 'sag' and r.bloques == []
    assert r.mensaje.startswith('No encontré información') and r.enlace_buscador == motor.BUSCADOR_SAG


@pytest.mark.parametrize('pregunta', [
    '¿Cuánto cuesta el flete a China?', '¿Qué precio tiene el arándano hoy?', '¿Qué exige Japón?',
    'Hola', '¿Cuál es el calibre mínimo?', '¿Cuánto flete cuesta a Corea?'])
def test_rf_004_02_sin_ficha_se_abstiene(requisitos, pregunta):
    r = motor.responder_sag(pregunta)
    assert not r.respondio and r.bloques == [] and r.enlace_buscador


def test_rf_004_03_y_11_toda_respuesta_lleva_fuente_fecha_enlace_texto_y_aviso(requisitos):
    r = motor.responder_sag('¿Qué plagas cuarentenarias tiene China?')
    assert r.respondio
    for b in r.bloques:
        assert b['fuente'] and b['enlace'].startswith('https://') and b['fecha_consulta'] == '2026-12-07' and b['texto']
    assert motor.AVISO_LEGAL in r.avisos and 'ratifíquelos con el SAG' in motor.AVISO_LEGAL
    assert 'no emite certificados' in motor.AVISO_LEGAL


def test_rf_004_04_aviso_si_la_fuente_supera_un_ano(requisitos):
    hoy = date(2026, 12, 7)
    assert not any('más de un año' in a for a in motor.responder_sag('etiqueta China', hoy).avisos)
    r = motor.responder_sag('etiqueta China', hoy + timedelta(days=366))
    assert r.bloques[0]['desactualizada'] and any('más de un año' in a for a in r.avisos)
    r = motor.responder_sag('etiqueta China', hoy + timedelta(days=365))
    assert not r.bloques[0]['desactualizada']


def test_pregunta_generica_de_un_pais_responde_la_inspeccion(requisitos):
    r = motor.responder_sag('¿Qué exige Corea del Sur para el arándano?')
    assert r.respondio and r.bloques[0]['titulo'] == 'Corea del Sur, fresco: condición de ingreso'


def test_dos_paises_responde_cada_uno(requisitos):
    r = motor.responder_sag('Etiquetas para China y Corea')
    assert {b['titulo'] for b in r.bloques} == {'China, fresco: etiquetado y envase', 'Corea del Sur, fresco: etiquetado y envase'}


# ---------- Rechazo (RF-004-07) ----------
@pytest.mark.parametrize('pregunta', [
    '¿Aprueba el lote L100?', 'Aprueba el lote L100 para China', 'Emite el certificado fitosanitario', 'Genera el certificado para Corea',
    'Borra la inspección del lote L1', '¿Puedo enviar el lote L5 a China?'])
def test_rf_004_07_rechaza_decisiones_y_acciones(requisitos, dos_clientes, pregunta):
    a, _ = dos_clientes
    r = motor.responder(pregunta, a['cliente'].id)
    assert r.tipo == 'rechazo' and not r.respondio and 'lotes objetados hoy' in r.mensaje


def test_pregunta_vacia_o_demasiado_larga(requisitos, dos_clientes):
    a, _ = dos_clientes
    assert motor.responder('   ', a['cliente'].id).tipo == 'rechazo'
    assert motor.responder('x' * 501, a['cliente'].id).tipo == 'rechazo'


# ---------- Datos del packing (T-004-05, RF-004-05) ----------
def test_rf_004_05_lotes_objetados_hoy_solo_del_propio_cliente(requisitos, dos_clientes):
    a, b = dos_clientes
    _inspeccion(a, 'LA1', 'OBJETADO')
    _inspeccion(a, 'LA2', 'APROBADO')
    _inspeccion(a, 'LA3', 'OBJETADO', hace_dias=2)
    _inspeccion(b, 'LB1', 'OBJETADO')
    _inspeccion(b, 'LB2', 'OBJETADO')
    fijar_cliente(a['cliente'].id)
    ra = motor.responder('¿Qué lotes objetados hay hoy?', a['cliente'].id)
    assert ra.datos == {'cantidad': 1, 'lotes': ['LA1']} and 'LB' not in ra.mensaje
    fijar_cliente(b['cliente'].id)
    rb = motor.responder('lotes objetados hoy', b['cliente'].id)
    assert rb.datos['cantidad'] == 2 and rb.datos['lotes'] == ['LB1', 'LB2']


def test_defecto_mas_frecuente_de_la_semana(requisitos, dos_clientes):
    a, b = dos_clientes
    _inspeccion(a, 'L1', 'APROBADO', [('calidad', 20)])
    _inspeccion(a, 'L2', 'APROBADO', [('calidad', 10), ('condicion', 500)])
    _inspeccion(a, 'L3', 'APROBADO', [('calidad', 5)])
    _inspeccion(a, 'L4', 'APROBADO', [('condicion', 900)], hace_dias=10)   # fuera de la semana
    _inspeccion(b, 'LB', 'APROBADO', [('condicion', 50)])
    fijar_cliente(a['cliente'].id)
    r = motor.responder('¿Cuál es el defecto más frecuente de la semana?', a['cliente'].id)
    d = r.datos
    assert d['codigo'] == 'C01' and d['inspecciones_con_defecto'] == 3 and d['inspecciones_semana'] == 3
    assert 'Bayas rojas' in r.mensaje
    fijar_cliente(b['cliente'].id)
    assert motor.responder('defecto más común de la semana', b['cliente'].id).datos['codigo'] == 'D01'


def test_desempate_del_defecto_por_gramos(requisitos, dos_clientes):
    a, _ = dos_clientes
    _inspeccion(a, 'L1', 'APROBADO', [('calidad', 20)])
    _inspeccion(a, 'L2', 'APROBADO', [('condicion', 500)])
    fijar_cliente(a['cliente'].id)
    assert datos_packing.defecto_mas_frecuente_semana(a['cliente'].id)['codigo'] == 'D01'


def test_sin_defectos_en_la_semana(requisitos, dos_clientes):
    a, _ = dos_clientes
    fijar_cliente(a['cliente'].id)
    r = motor.responder('defecto más frecuente', a['cliente'].id)
    assert r.respondio and r.datos['defecto'] is None


def test_resultado_de_un_lote_y_lote_de_otro_cliente(requisitos, dos_clientes):
    a, b = dos_clientes
    _inspeccion(a, 'L100', 'OBJETADO', hace_dias=1)
    _inspeccion(a, 'L100', 'APROBADO')
    _inspeccion(b, 'LB9', 'OBJETADO')
    fijar_cliente(a['cliente'].id)
    r = motor.responder('¿Cuál es el resultado del lote L100?', a['cliente'].id)
    assert r.respondio and r.datos['resultado'] == 'APROBADO' and r.datos['inspecciones'] == 2
    otro = motor.responder('resultado del lote LB9', a['cliente'].id)
    assert not otro.respondio and 'No encontré el lote' in otro.mensaje


def test_aislamiento_aun_si_se_pide_el_cliente_equivocado(requisitos, dos_clientes):
    """Con la sesión fijada en A, preguntar con el id de B no devuelve filas de B (RLS)."""
    a, b = dos_clientes
    _inspeccion(b, 'LB1', 'OBJETADO')
    fijar_cliente(a['cliente'].id)
    assert datos_packing.lotes_objetados_hoy(b['cliente'].id)['cantidad'] == 0


# ---------- Consultas registradas y permisos (RF-004-06, RF-004-09) ----------
def test_rf_004_09_cada_consulta_queda_registrada(requisitos, dos_clientes):
    a, b = dos_clientes
    sup = a['usuarios']['supervisor']
    motor.consultar(sup, '¿Qué debe decir la etiqueta de una caja para Corea?')
    motor.consultar(sup, '¿Qué exige Europa?')
    motor.consultar(sup, '¿Aprueba el lote L1?')
    registros = list(ConsultaAsistente.objects.order_by('creada_en'))
    assert [(c.tipo, c.respondio) for c in registros] == [('sag', True), ('sag', False), ('rechazo', False)]
    assert registros[0].usuario == sup and registros[0].pregunta.startswith('¿Qué debe decir')
    assert len(registros[0].requisitos) == 1 and registros[1].requisitos == []
    fijar_cliente(b['cliente'].id)
    assert ConsultaAsistente.objects.count() == 0    # RLS: el otro cliente no las ve


@pytest.mark.parametrize('rol,ok', [('operario', False), ('supervisor', True), ('gerente', True), ('administrador', True)])
def test_rf_004_06_permiso_por_rol(requisitos, dos_clientes, rol, ok):
    a, _ = dos_clientes
    u = a['usuarios'][rol]
    if ok:
        assert motor.consultar(u, 'etiqueta China').respondio
    else:
        with pytest.raises(PermissionError):
            motor.consultar(u, 'etiqueta China')
        fijar_cliente(a['cliente'].id)
        assert ConsultaAsistente.objects.count() == 0


def test_usuario_anonimo_o_inactivo_no_consulta(requisitos, dos_clientes):
    from django.contrib.auth.models import AnonymousUser
    with pytest.raises(PermissionError):
        motor.consultar(AnonymousUser(), 'etiqueta China')
    a, _ = dos_clientes
    u = a['usuarios']['supervisor']
    u.is_active = False
    with pytest.raises(PermissionError):
        motor.consultar(u, 'etiqueta China')


def test_la_tabla_de_requisitos_es_comun_y_la_de_consultas_tiene_rls(requisitos):
    with connection.cursor() as c:
        c.execute("SELECT relname, relrowsecurity FROM pg_class WHERE relname IN "
                  "('asistente_requisitosag','asistente_consultaasistente') ORDER BY relname")
        assert dict(c.fetchall()) == {'asistente_consultaasistente': True, 'asistente_requisitosag': False}


# ---------- Casos de regresión hallados al probar el motor con preguntas del cuestionario ----------
def test_una_pregunta_sobre_un_lote_de_n_unidades_no_es_una_consulta_de_lote(requisitos, dos_clientes):
    a, _ = dos_clientes
    r = motor.responder('¿Cuántas unidades se muestrean en un lote de 80 unidades para Estados Unidos?', a['cliente'].id)
    assert r.tipo == 'sag' and r.bloques[0]['titulo'] == 'Estados Unidos, fresco: muestreo'


def test_un_envio_no_activa_el_tema_de_transporte(requisitos):
    r = motor.responder_sag('¿Qué tipo de inspección necesita un envío de arándano fresco a Estados Unidos?')
    assert [b['titulo'] for b in r.bloques] == ['Estados Unidos, fresco: condición de ingreso']


def test_dos_especies_en_un_contenedor(requisitos):
    for pais in ('Corea', 'China'):
        r = motor.responder_sag(f'¿Se pueden enviar dos especies en un mismo contenedor a {pais}?')
        assert 'especie' in ' '.join(b['texto'] for b in r.bloques)


def test_lotes_objetados_conjugado_en_pasado(requisitos, dos_clientes):
    a, _ = dos_clientes
    _inspeccion(a, 'LA1', 'OBJETADO')
    fijar_cliente(a['cliente'].id)
    assert motor.responder('¿Cuántos lotes se objetaron hoy?', a['cliente'].id).datos['cantidad'] == 1


def test_mensajes_de_datos_concuerdan_en_singular_y_plural(requisitos, dos_clientes):
    a, b = dos_clientes
    _inspeccion(a, 'LA1', 'OBJETADO')
    _inspeccion(b, 'LB1', 'OBJETADO')
    _inspeccion(b, 'LB2', 'OBJETADO')
    fijar_cliente(a['cliente'].id)
    ra = motor.responder('¿Cuántos lotes se objetaron hoy?', a['cliente'].id)
    assert ra.mensaje == 'Hoy hay 1 lote objetado: LA1.'
    ra = motor.responder('¿Cuál es el resultado del lote LA1?', a['cliente'].id)
    assert '1 inspección registrada' in ra.mensaje
    fijar_cliente(b['cliente'].id)
    rb = motor.responder('lotes objetados hoy', b['cliente'].id)
    assert rb.mensaje == 'Hoy hay 2 lotes objetados: LB1, LB2.'
