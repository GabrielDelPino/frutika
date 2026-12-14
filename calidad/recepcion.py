"""Recepción de lotes (paso 1 del flujo del packing): guía, peso, bins y cuartel.

Es idempotente: la clave es el código de lote dentro del cliente. Reenviar la misma recepción no cambia nada.
Si el lote ya existe (porque el operario lo creó al inspeccionar), se completan sus datos de recepción.
"""
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.utils import timezone
from .models import Lote, Variedad
from .sync import Rechazo, _ts


def _decimal(v, campo):
    if v in (None, ''):
        return None
    try:
        d = Decimal(str(v)).quantize(Decimal('0.01'))
    except InvalidOperation:
        raise Rechazo(f'{campo}: valor no válido')
    if not d.is_finite() or d <= 0 or d > 1_000_000:
        raise Rechazo(f'{campo} debe ser mayor que cero y razonable')
    return d


def _entero(v, campo):
    if v in (None, ''):
        return None
    try:
        n = int(v)
    except (TypeError, ValueError):
        raise Rechazo(f'{campo}: valor no válido')
    if n <= 0 or n > 100_000:
        raise Rechazo(f'{campo} debe ser mayor que cero y razonable')
    return n


def _recibir(usuario, rec):
    codigo = str(rec.get('codigo') or '').strip().upper()
    if not codigo:
        raise Rechazo('Falta el código de lote')
    variedad = Variedad.objects.filter(id=rec.get('variedad_id')).first()
    if variedad is None:
        raise Rechazo('Variedad desconocida para este cliente')
    datos = dict(productor=str(rec.get('productor') or '').strip()[:120], csg=str(rec.get('csg') or '').strip()[:20],
                 guia_despacho=str(rec.get('guia_despacho') or '').strip()[:30],
                 cuartel=str(rec.get('cuartel') or '').strip()[:40],
                 peso_kg=_decimal(rec.get('peso_kg'), 'Peso del lote'), bins=_entero(rec.get('bins'), 'Bins'))
    lote = Lote.objects.select_for_update().filter(codigo=codigo).first()
    if lote is None:
        Lote.objects.create(cliente_id=usuario.cliente_id, codigo=codigo, variedad=variedad,
                            recibido_en=_ts(rec.get('recibida_en')) or timezone.now(), recibido_por=usuario, **datos)
        return 'creado'
    if lote.variedad_id != variedad.id:
        raise Rechazo(f'El lote {codigo} ya existe con la variedad {lote.variedad}; corrija la variedad o el código')
    if lote.recibido_en and all(getattr(lote, k) == v for k, v in datos.items()):
        return 'sin_cambios'
    for k, v in datos.items():
        setattr(lote, k, v)
    lote.recibido_en = lote.recibido_en or _ts(rec.get('recibida_en')) or timezone.now()
    lote.recibido_por = lote.recibido_por or usuario
    lote.save()
    return 'actualizado'


def recibir_lotes(usuario, recepciones):
    resultados = []
    for rec in recepciones:
        try:
            with transaction.atomic():
                estado = _recibir(usuario, rec if isinstance(rec, dict) else {})
            resultados.append({'codigo': str(rec.get('codigo', '')).strip().upper(), 'estado': estado})
        except (Rechazo, ValueError) as e:
            resultados.append({'codigo': str((rec or {}).get('codigo', '')) if isinstance(rec, dict) else '',
                               'estado': 'rechazado', 'motivo': str(e)})
    return resultados
