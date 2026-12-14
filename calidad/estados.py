"""Estado de un lote, calculado a partir de sus inspecciones (no se guarda).

recibido       el lote está registrado y todavía no tiene inspecciones (pendiente de inspección)
inspeccionado  tiene al menos una inspección
revisado       el supervisor corrigió al menos una de sus inspecciones desde el panel (no significa que todas se hayan revisado)

El estado es el avance del lote en el proceso. El resultado de calidad (APROBADO u OBJETADO)
es otro dato: sale de las reglas de cada inspección y no cambia con el estado.
"""
from django.db.models import Count, OuterRef, Q, Subquery

RECIBIDO, INSPECCIONADO, REVISADO = 'recibido', 'inspeccionado', 'revisado'
ETIQUETAS = {
    RECIBIDO: 'Pendiente de inspección',
    INSPECCIONADO: 'Inspeccionado',
    REVISADO: 'Con corrección del supervisor',
}


def estado_de(n_inspecciones, n_revisadas):
    if n_revisadas:
        return REVISADO
    return INSPECCIONADO if n_inspecciones else RECIBIDO


def anotar(qs):
    """Agrega a una consulta de lotes: n_insp, n_rev y resultado de la última inspección."""
    from .models import Inspeccion
    ultima = Inspeccion.objects.filter(lote=OuterRef('pk')).order_by('-registrada_en').values('resultado')[:1]
    return qs.annotate(
        n_insp=Count('inspecciones', distinct=True),
        n_rev=Count('inspecciones', filter=Q(inspecciones__versiones__origen='panel'), distinct=True),
        ultimo_resultado=Subquery(ultima),
    )


def estado_del_lote(lote):
    """Estado de un lote suelto (dos consultas pequeñas)."""
    n = lote.inspecciones.count()
    r = lote.inspecciones.filter(versiones__origen='panel').distinct().count()
    return estado_de(n, r)
