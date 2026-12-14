"""Carga datos de demostración: dos clientes, usuarios por rol, catálogo y algunas inspecciones.
Los rangos y tolerancias son valores de ejemplo, por validar con el asesor agronómico y el cliente."""
import random
import uuid
from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from calidad.models import Lote, Mercado, RangoCalidad, TipoDefecto, UmbralAlerta, Variedad
from calidad.sync import sincronizar
from core.models import Cliente, Usuario
from core.rls import fijar_cliente

DEFECTOS = [
    ('C01', 'Bayas rojas', 'calidad'), ('C02', 'Bayas verdes', 'calidad'), ('C03', 'Déficit de bloom', 'calidad'),
    ('C04', 'Pedicelo', 'calidad'), ('C05', 'Polvo o tierra', 'calidad'), ('C06', 'Precalibre menor a 12 mm', 'calidad'),
    ('C07', 'Restos florales', 'calidad'), ('C08', 'Russet o cicatrices', 'calidad'),
    ('D01', 'Bayas blandas', 'condicion'), ('D02', 'Daño por insecto', 'condicion'), ('D03', 'Deshidratación', 'condicion'),
    ('D04', 'Exudación', 'condicion'), ('D05', 'Heridas abiertas o partidas', 'condicion'), ('D06', 'Machucón', 'condicion'),
    ('D07', 'Pedicelo desgarrado', 'condicion'), ('D08', 'Pudrición u hongos', 'condicion'), ('D09', 'Sobremaduros', 'condicion'),
]
MERCADOS = [  # nombre, inspección SAG, tolerancia calidad, condición, total, calibre mínimo
    ('Estados Unidos', 'usda', 10, 5, 12, None), ('China', 'origen', 5, 3, 7, 14),
    ('Corea del Sur', 'origen', 5, 3, 7, 14), ('Europa', 'origen', 8, 4, 10, 12),
]
RANGOS = {'temperatura_c': (0, 20), 'brix': (10, None), 'firmeza': (60, None), 'peso_fruto_g': (1.5, None),
          'calibre_mm': (10, None), 'bloom_pct': (70, None)}
CLAVE = 'frutika2026'


def completar_recepcion(recepcionista):
    """Da datos de recepción (peso, bins, cuartel, hora y quién recibió) a los lotes que no los tienen.
    Quien llama debe haber fijado el cliente (RLS). Es repetible: no toca los lotes que ya tienen recepción."""
    rnd = random.Random(7)
    n = 0
    for lote in Lote.objects.filter(recibido_en__isnull=True).order_by('creado_en'):
        peso = rnd.choice(range(450, 2450, 50))
        lote.peso_kg = Decimal(peso)
        lote.bins = max(1, round(peso / rnd.choice([18, 20, 22, 24])))
        lote.cuartel = lote.cuartel or f'C-{rnd.randint(1, 9)}'
        lote.recibido_en = lote.creado_en
        lote.recibido_por = recepcionista
        lote.save(update_fields=['peso_kg', 'bins', 'cuartel', 'recibido_en', 'recibido_por'])
        n += 1
    return n


class Command(BaseCommand):
    help = 'Carga clientes, usuarios, catálogo e inspecciones de demostración'

    def add_arguments(self, p):
        p.add_argument('--sin-inspecciones', action='store_true')

    def handle(self, *a, **o):
        if Cliente.objects.exists():
            self.stdout.write('Ya hay datos; no se carga nada.')
            return
        for nombre, rut, sufijo, variedades, n in [
                ('Packing Demo Ñuble', '76000001-1', '', ['Legacy', 'Duke', 'Brigitta', 'Emerald'], 24),
                ('Packing Prueba Biobío', '76000002-K', '_b', ['Legacy', 'Duke'], 6)]:
            with transaction.atomic():
                c = Cliente.objects.create(nombre=nombre, rut=rut)
                fijar_cliente(c.id)
                us = {}
                for usuario, rol, nom in [(f'recepcion{sufijo}', 'recepcionista', 'Recepcionista Uno'),
                                          (f'operario1{sufijo}', 'operario', 'Operario Uno'), (f'operario2{sufijo}', 'operario', 'Operario Dos'),
                                          (f'supervisor{sufijo}', 'supervisor', 'Supervisora Calidad'), (f'gerente{sufijo}', 'gerente', 'Gerente Planta'),
                                          (f'admin{sufijo}', 'administrador', 'Administración')]:
                    u = Usuario(username=usuario, rol=rol, cliente=c, first_name=nom)
                    u.set_password(CLAVE)
                    u.save()
                    us[rol] = us.get(rol) or u
                vs = [Variedad.objects.create(cliente=c, nombre=v) for v in variedades]
                for v in vs:
                    for p, (mn, mx) in RANGOS.items():
                        RangoCalidad.objects.create(cliente=c, variedad=v, parametro=p, minimo=mn, maximo=mx)
                    UmbralAlerta.objects.create(cliente=c, variedad=v, defectos_pct_max=15)
                ms = [Mercado.objects.create(cliente=c, nombre=m, inspeccion_sag=s, tolerancia_calidad_pct=a,
                                             tolerancia_condicion_pct=b, tolerancia_total_pct=t, calibre_min_mm=cm)
                      for m, s, a, b, t, cm in MERCADOS]
                ts = [TipoDefecto.objects.create(cliente=c, codigo=cod, nombre=nom, categoria=cat) for cod, nom, cat in DEFECTOS]
                if not o['sin_inspecciones']:
                    sincronizar(us['operario'], self._inspecciones(n, vs, ms, ts), 'demo-carga')
                    completar_recepcion(us['recepcionista'])   # los lotes de demostración llegan con peso y bins
            self.stdout.write(f'{nombre}: usuarios recepcion{sufijo}, operario1{sufijo}, operario2{sufijo}, supervisor{sufijo}, gerente{sufijo}, admin{sufijo} (clave {CLAVE})')

    def _inspecciones(self, n, vs, ms, ts):
        rnd = random.Random(42)
        ahora = timezone.now()
        regs = []
        for k in range(n):
            lote = f'L{2611 + k // 3:04d}'
            defs = []
            for t in rnd.sample(ts, 4):
                defs.append({'tipo_defecto_id': str(t.id), 'gramos': rnd.choice([0, 5, 10, 15, 20, 30, 45])})
            regs.append({
                'id': str(uuid.uuid4()), 'registrada_en': (ahora - timedelta(hours=3 * (n - k))).isoformat(),
                'lote': {'codigo': lote, 'variedad_id': str(vs[(k // 3) % len(vs)].id), 'productor': f'Productor {k // 3 + 1}',
                         'csg': f'{80000 + k // 3}', 'guia_despacho': f'{5400 + k // 3}'},
                'valores': {'mercado_id': str(ms[k % len(ms)].id), 'muestra_g': 1000,
                            'temperatura_c': round(rnd.uniform(8, 22), 1), 'brix': round(rnd.uniform(9.5, 14), 1),
                            'firmeza': round(rnd.uniform(55, 90), 1), 'peso_fruto_g': round(rnd.uniform(1.6, 2.8), 2),
                            'calibre_mm': rnd.choice([11, 12, 13, 14, 15, 16]), 'bloom_pct': rnd.choice([60, 75, 85, 95]),
                            'observaciones': ''},
                'defectos': defs, 'campos_ts': {},
            })
        return regs
