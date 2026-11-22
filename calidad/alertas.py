"""Alertas por lote: si el promedio de defectos de un lote supera el umbral de su variedad,
se genera una alerta pendiente (una por lote y umbral mientras no se revise)."""
from decimal import Decimal
from django.db.models import Avg, F
from .models import Alerta, Inspeccion, UmbralAlerta


def revisar_lotes(ids_inspeccion):
    lotes = {i.lote for i in Inspeccion.objects.filter(id__in=list(ids_inspeccion)).select_related('lote__variedad')}
    nuevas = []
    for lote in lotes:
        prom = lote.inspecciones.aggregate(p=Avg(F('defectos_calidad_pct') + F('defectos_condicion_pct')))['p']
        if prom is None:
            continue
        prom = Decimal(prom).quantize(Decimal('0.01'))
        for u in UmbralAlerta.objects.filter(variedad=lote.variedad, activo=True):
            if prom > u.defectos_pct_max and not Alerta.objects.filter(lote=lote, umbral=u, estado='pendiente').exists():
                nuevas.append(Alerta.objects.create(cliente_id=lote.cliente_id, lote=lote, umbral=u, defectos_pct_lote=prom))
    return nuevas
