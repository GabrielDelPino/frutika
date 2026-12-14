"""Consultas del asistente sobre los datos del propio packing (RF-004-05).

Son tres consultas fijas, sin texto libre hacia la base: todo pasa por el ORM con parámetros. Cada función
filtra por cliente y además corre bajo RLS (la sesión debe tener fijado app.cliente_id).
"""
from datetime import timedelta
from django.db.models import Count, Sum
from django.utils import timezone
from calidad.models import Inspeccion, InspeccionDefecto, Lote

DIAS_SEMANA = 7


def _inicio_dia(ahora=None):
    ahora = timezone.localtime(ahora or timezone.now())
    return ahora.replace(hour=0, minute=0, second=0, microsecond=0)


def lotes_objetados_hoy(cliente_id, ahora=None):
    """Lotes con al menos una inspección OBJETADA registrada hoy (hora local)."""
    inicio = _inicio_dia(ahora)
    filas = (Inspeccion.objects.filter(cliente_id=cliente_id, resultado='OBJETADO', registrada_en__gte=inicio,
                                       registrada_en__lt=inicio + timedelta(days=1))
             .values_list('lote__codigo', flat=True).distinct().order_by('lote__codigo'))
    codigos = list(filas)
    return {'cantidad': len(codigos), 'lotes': codigos}


def defecto_mas_frecuente_semana(cliente_id, ahora=None):
    """Defecto presente en más inspecciones de los últimos 7 días (desempate: más gramos). None si no hay."""
    desde = _inicio_dia(ahora) - timedelta(days=DIAS_SEMANA - 1)
    total = Inspeccion.objects.filter(cliente_id=cliente_id, registrada_en__gte=desde).count()
    fila = (InspeccionDefecto.objects.filter(cliente_id=cliente_id, inspeccion__registrada_en__gte=desde)
            .values('tipo_defecto__codigo', 'tipo_defecto__nombre')
            .annotate(inspecciones=Count('inspeccion', distinct=True), gramos=Sum('gramos'))
            .order_by('-inspecciones', '-gramos', 'tipo_defecto__codigo').first())
    if not fila:
        return {'defecto': None, 'inspecciones_semana': total}
    return {'defecto': fila['tipo_defecto__nombre'], 'codigo': fila['tipo_defecto__codigo'],
            'inspecciones_con_defecto': fila['inspecciones'], 'gramos': float(fila['gramos']),
            'inspecciones_semana': total}


def resultado_lote(cliente_id, codigo):
    """Resultado de la última inspección del lote. None si el lote no existe en este cliente."""
    lote = Lote.objects.filter(cliente_id=cliente_id, codigo__iexact=codigo).first()
    if not lote:
        return None
    ultima = lote.inspecciones.filter(cliente_id=cliente_id).order_by('-registrada_en').first()
    if not ultima:
        return {'lote': lote.codigo, 'inspecciones': 0, 'resultado': None}
    return {'lote': lote.codigo, 'inspecciones': lote.inspecciones.filter(cliente_id=cliente_id).count(),
            'resultado': ultima.resultado, 'registrada_en': ultima.registrada_en,
            'defectos_calidad_pct': float(ultima.defectos_calidad_pct),
            'defectos_condicion_pct': float(ultima.defectos_condicion_pct)}
