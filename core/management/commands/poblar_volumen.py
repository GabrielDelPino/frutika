"""Carga un volumen de inspecciones similar a una temporada del piloto, para las pruebas de carga.
3 tablets × 60 muestras por turno × 2 turnos × 90 días ≈ 32.400 inspecciones, con 4 defectos cada una."""
import random
import uuid
from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from calidad.models import Inspeccion, InspeccionDefecto, Lote, Mercado, TipoDefecto, Variedad
from core.models import Cliente, Usuario
from core.rls import fijar_cliente


class Command(BaseCommand):
    def add_arguments(self, p):
        p.add_argument('--inspecciones', type=int, default=32400)
        p.add_argument('--rut', default='76000001-1')

    def handle(self, *a, inspecciones, rut, **o):
        rnd = random.Random(7)
        c = Cliente.objects.get(rut=rut)
        with transaction.atomic():
            fijar_cliente(c.id)
            vs, ms, ts = list(Variedad.objects.all()), list(Mercado.objects.all()), list(TipoDefecto.objects.all())
            op = Usuario.objects.filter(cliente=c, rol='operario').first()
            ahora = timezone.now()
            n_lotes = inspecciones // 20
            lotes = Lote.objects.bulk_create([Lote(cliente=c, codigo=f'V{k:05d}', variedad=vs[k % len(vs)],
                                                   productor=f'Productor {k % 120}', csg=str(70000 + k % 120))
                                              for k in range(n_lotes)])
            insps, defs = [], []
            for k in range(inspecciones):
                i = Inspeccion(id=uuid.uuid4(), cliente=c, lote=lotes[k % n_lotes], mercado=ms[k % len(ms)], operario=op,
                               dispositivo=f'tablet-v{k % 3}', registrada_en=ahora - timedelta(minutes=4 * (inspecciones - k)),
                               muestra_g=1000, temperatura_c=Decimal(rnd.randint(80, 200)) / 10, brix=Decimal(rnd.randint(95, 140)) / 10,
                               firmeza=Decimal(rnd.randint(550, 900)) / 10, calibre_mm=rnd.choice([11, 12, 13, 14, 15]),
                               defectos_calidad_pct=Decimal(rnd.randint(0, 80)) / 10, defectos_condicion_pct=Decimal(rnd.randint(0, 50)) / 10,
                               resultado=rnd.choice(['APROBADO', 'APROBADO', 'OBJETADO']), campos_ts={})
                insps.append(i)
                for t in rnd.sample(ts, 4):
                    defs.append(InspeccionDefecto(cliente=c, inspeccion=i, tipo_defecto=t, gramos=rnd.choice([0, 5, 10, 20])))
            Inspeccion.objects.bulk_create(insps, batch_size=2000)
            InspeccionDefecto.objects.bulk_create(defs, batch_size=5000)
        self.stdout.write(f'{inspecciones} inspecciones, {len(defs)} defectos y {n_lotes} lotes cargados para {c}')
