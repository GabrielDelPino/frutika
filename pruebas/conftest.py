import uuid
import pytest
from django.db import transaction
from django.utils import timezone
from calidad.models import Mercado, RangoCalidad, TipoDefecto, UmbralAlerta, Variedad
from core.models import Cliente, Usuario
from core.rls import fijar_cliente


def crear_cliente(rut, sufijo):
    with transaction.atomic():
        return _crear(rut, sufijo)


def _crear(rut, sufijo):
    c = Cliente.objects.create(nombre=f'Cliente {sufijo}', rut=rut)
    fijar_cliente(c.id)
    us = {}
    for rol in ['recepcionista', 'operario', 'supervisor', 'gerente', 'administrador']:
        u = Usuario(username=f'{rol}_{sufijo}', rol=rol, cliente=c)
        u.set_password('clave-prueba-123')
        u.save()
        us[rol] = u
    v = Variedad.objects.create(cliente=c, nombre='Legacy')
    for p, mn, mx in [('temperatura_c', 0, 20), ('brix', 10, None), ('calibre_mm', 10, None)]:
        RangoCalidad.objects.create(cliente=c, variedad=v, parametro=p, minimo=mn, maximo=mx)
    UmbralAlerta.objects.create(cliente=c, variedad=v, defectos_pct_max=15)
    m = Mercado.objects.create(cliente=c, nombre='China', tolerancia_calidad_pct=5, tolerancia_condicion_pct=3,
                               tolerancia_total_pct=7, calibre_min_mm=14)
    tc = TipoDefecto.objects.create(cliente=c, codigo='C01', nombre='Bayas rojas', categoria='calidad')
    td = TipoDefecto.objects.create(cliente=c, codigo='D01', nombre='Bayas blandas', categoria='condicion')
    return {'cliente': c, 'usuarios': us, 'variedad': v, 'mercado': m, 'calidad': tc, 'condicion': td}


@pytest.fixture
def dos_clientes(db):
    a = crear_cliente('76000001-1', 'a')
    b = crear_cliente('76000002-K', 'b')
    return a, b


def registro(cli, lote='L1', **valores):
    v = {'mercado_id': str(cli['mercado'].id), 'muestra_g': 1000, 'temperatura_c': 12, 'brix': 11, 'calibre_mm': 15,
         'observaciones': ''}
    v.update(valores)
    return {'id': str(uuid.uuid4()), 'registrada_en': timezone.now().isoformat(),
            'lote': {'codigo': lote, 'variedad_id': str(cli['variedad'].id)}, 'valores': v,
            'defectos': [{'tipo_defecto_id': str(cli['calidad'].id), 'gramos': 20}], 'campos_ts': {}}
