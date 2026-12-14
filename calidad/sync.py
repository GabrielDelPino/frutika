"""Sincronización idempotente con fusión por campo.

Cada registro llega con el id generado en la tablet y, por campo, la hora en que se editó en el
dispositivo (campos_ts). Reglas:
- Si el id no existe, se crea (estado "creado").
- Si existe y un campo trae el mismo valor, no se toca: reenviar no duplica ni cambia nada ("sin_cambios").
- Si el valor difiere, gana la edición más reciente. Si el servidor tenía una edición de otro origen,
  se registra un conflicto con ambos valores y el ganador.
- Un campo sin hora de edición no lo editó la tablet desde su última confirmación: se conserva el valor del servidor.
- Cada cambio sobre un registro existente guarda la versión anterior (version_inspeccion).
- Si el registro no pasa las validaciones, se rechaza con el motivo y queda pendiente en la tablet.
"""
from datetime import datetime
from decimal import Decimal, InvalidOperation
from django.db import transaction
from django.utils import timezone
from . import reglas
from .models import (Conflicto, Inspeccion, InspeccionDefecto, Lote, Mercado, Sincronizacion,
                     SugerenciaVision, TipoDefecto, VersionInspeccion, Variedad)

NUMERICOS = ['muestra_g', 'temperatura_c', 'brix', 'firmeza', 'peso_fruto_g', 'calibre_mm', 'bloom_pct']


class Rechazo(Exception):
    pass


def _num(v):
    if v in (None, ''):
        return None
    try:
        return Decimal(str(v)).quantize(Decimal('0.01'))
    except InvalidOperation:
        raise Rechazo(f'Valor numérico no válido: {v!r}')


def _ts(v):
    if not v:
        return None
    dt = datetime.fromisoformat(str(v).replace('Z', '+00:00'))
    return dt if dt.tzinfo else timezone.make_aware(dt)


def foto_de_valores(insp):
    """Valores comparables del registro (para versiones, conflictos y conciliación)."""
    d = {k: (str(getattr(insp, k)) if getattr(insp, k) is not None else None) for k in NUMERICOS}
    d['mercado_id'] = str(insp.mercado_id) if insp.mercado_id else None
    d['observaciones'] = insp.observaciones
    d['defectos'] = sorted([[str(x.tipo_defecto_id), str(x.gramos)] for x in insp.defectos.all()])
    return d


def _normalizar(reg):
    v = reg.get('valores') or {}
    out = {k: (str(_num(v.get(k))) if _num(v.get(k)) is not None else None) for k in NUMERICOS}
    out['mercado_id'] = v.get('mercado_id') or None
    out['observaciones'] = (v.get('observaciones') or '').strip()
    defs = []
    for d in reg.get('defectos') or []:
        g = _num(d.get('gramos'))
        if g is None or g == 0:
            continue
        if g < 0:
            raise Rechazo('Los gramos de un defecto no pueden ser negativos')
        defs.append([str(d['tipo_defecto_id']), str(g)])
    out['defectos'] = sorted(defs)
    if out['muestra_g'] is None:
        out['muestra_g'] = '1000.00'
    return out


def _aplicar(insp, valores):
    for k in NUMERICOS:
        setattr(insp, k, Decimal(valores[k]) if valores[k] is not None else None)
    insp.mercado_id = valores['mercado_id']
    insp.observaciones = valores['observaciones']


def _guardar_defectos(insp, defectos):
    insp.defectos.all().delete()
    tipos = {str(t.id): t for t in TipoDefecto.objects.filter(id__in=[d[0] for d in defectos])}
    for tid, g in defectos:
        if tid not in tipos:
            raise Rechazo('Tipo de defecto desconocido para este cliente')
        InspeccionDefecto.objects.create(cliente_id=insp.cliente_id, inspeccion=insp, tipo_defecto=tipos[tid], gramos=Decimal(g))


def _validar_y_evaluar(insp):
    if insp.mercado_id and not Mercado.objects.filter(id=insp.mercado_id).exists():
        raise Rechazo('Mercado desconocido para este cliente')
    try:
        reglas.evaluar_inspeccion(insp)
    except ValueError as e:
        raise Rechazo(str(e))


def procesar_registro(reg, usuario, sinc, dispositivo):
    valores = _normalizar(reg)
    ts_in = {k: _ts(t) for k, t in (reg.get('campos_ts') or {}).items()}
    ahora = timezone.now()
    insp = Inspeccion.objects.select_for_update().filter(id=reg['id']).first()

    if insp is None:
        lote_d = reg.get('lote') or {}
        if not lote_d.get('codigo'):
            raise Rechazo('Falta el código de lote')
        variedad = Variedad.objects.filter(id=lote_d.get('variedad_id')).first()
        if variedad is None:
            raise Rechazo('Variedad desconocida para este cliente')
        lote, _ = Lote.objects.get_or_create(
            cliente_id=usuario.cliente_id, codigo=lote_d['codigo'].strip().upper(),
            defaults=dict(variedad=variedad, productor=lote_d.get('productor', ''), csg=lote_d.get('csg', ''),
                          guia_despacho=lote_d.get('guia_despacho', '')))
        if lote.variedad_id != variedad.id:
            raise Rechazo(f'El lote {lote.codigo} es de la variedad {lote.variedad}; corrija la variedad o el código de lote')
        insp = Inspeccion(id=reg['id'], cliente_id=usuario.cliente_id, lote=lote, operario=usuario,
                          dispositivo=dispositivo, sincronizacion=sinc,
                          registrada_en=_ts(reg.get('registrada_en')) or ahora,
                          campos_ts={k: (ts_in.get(k) or ahora).isoformat() for k in Inspeccion.CAMPOS_EDITABLES})
        _aplicar(insp, valores)
        insp.save()
        _guardar_defectos(insp, valores['defectos'])
        _validar_y_evaluar(insp)
        insp.save()
        return insp, 'creado'

    actual = foto_de_valores(insp)
    cambios, conflictos = {}, []
    for campo in Inspeccion.CAMPOS_EDITABLES:
        nuevo, viejo = valores[campo], actual[campo]
        if nuevo == viejo:
            continue
        t_srv = _ts(insp.campos_ts.get(campo))
        t_new = ts_in.get(campo)
        if t_new is None:
            # La tablet no editó este campo desde su última confirmación: trae el valor que conocía y se
            # conserva el del servidor, sin registrar un conflicto que no existe (PR-04b).
            continue
        gana_recibido = t_new is not None and (t_srv is None or t_new > t_srv)
        origen_srv = insp.campos_ts.get(f'_disp_{campo}', insp.dispositivo)
        if origen_srv != dispositivo:
            conflictos.append((campo, viejo, nuevo, 'recibido' if gana_recibido else 'servidor'))
        if gana_recibido:
            cambios[campo] = (nuevo, t_new)

    for campo, viejo, nuevo, ganador in conflictos:
        Conflicto.objects.create(cliente_id=insp.cliente_id, inspeccion=insp, sincronizacion=sinc, campo=campo,
                                 valor_servidor=viejo, valor_recibido=nuevo, ganador=ganador)
    if not cambios:
        return insp, ('conflicto' if conflictos else 'sin_cambios')

    VersionInspeccion.objects.create(cliente_id=insp.cliente_id, inspeccion=insp, usuario=usuario,
                                     numero=insp.version_actual, datos=actual, origen='tablet',
                                     motivo=f'Edición sincronizada desde {dispositivo or "dispositivo"}')
    nuevos = dict(actual)
    for campo, (valor, t) in cambios.items():
        nuevos[campo] = valor
        insp.campos_ts[campo] = t.isoformat()
        insp.campos_ts[f'_disp_{campo}'] = dispositivo
    _aplicar(insp, nuevos)
    if 'defectos' in cambios:
        _guardar_defectos(insp, nuevos['defectos'])
    _validar_y_evaluar(insp)
    insp.version_actual += 1
    insp.sincronizacion = sinc
    insp.save()
    return insp, ('conflicto' if conflictos else 'actualizado')


def guardar_sugerencia(insp, sug):
    """Guarda o actualiza la sugerencia de madurez de la inspección (spec 005, RF-005-05 y RF-005-07).
    Es idempotente porque hay una sola sugerencia por inspección. Si los datos no son válidos, se descarta la
    sugerencia y la inspección se guarda igual: la sugerencia es un registro de auditoría, no un dato de calidad.
    Devuelve True si se guardó."""
    if not isinstance(sug, dict):
        return False
    try:
        conteos = {k: int(sug.get(k) or 0) for k in ('n_maduro', 'n_rojo', 'n_verde', 'n_revisar')}
        gramos = {k: _num(sug.get(k)) for k in ('c01_sugerido_g', 'c02_sugerido_g', 'c01_final_g', 'c02_final_g')}
        piso, umbral = (Decimal(str(sug.get(k))).quantize(Decimal('0.001')) for k in ('piso', 'umbral'))
        version, decision = str(sug.get('version_modelo') or '').strip(), sug.get('decision')
        creada = _ts(sug.get('creada_en')) or timezone.now()
        ms = int(sug['ms']) if sug.get('ms') is not None else None
    except (TypeError, ValueError, InvalidOperation, KeyError, Rechazo):
        return False
    if (not version or len(version) > 40 or decision not in dict(SugerenciaVision.DECISIONES)
            or not piso.is_finite() or not umbral.is_finite() or not (0 <= piso <= 1) or not (0 <= umbral <= 1)
            or any(v < 0 for v in conteos.values()) or any(v is not None and v < 0 for v in gramos.values())
            or (ms is not None and ms < 0)):
        return False
    SugerenciaVision.objects.update_or_create(
        inspeccion=insp, defaults=dict(cliente_id=insp.cliente_id, version_modelo=version, piso=piso, umbral=umbral,
                                       decision=decision, ms=ms, creada_en=creada, **conteos, **gramos))
    return True


def sincronizar(usuario, registros, dispositivo=''):
    sinc = Sincronizacion.objects.create(cliente_id=usuario.cliente_id, usuario=usuario, dispositivo=dispositivo,
                                         n_registros=len(registros))
    resultados = []
    for reg in registros:
        try:
            with transaction.atomic():
                insp, estado = procesar_registro(reg, usuario, sinc, dispositivo)
                guardar_sugerencia(insp, reg.get('sugerencia_vision'))
            resultados.append({'id': str(insp.id), 'estado': estado, 'version': insp.version_actual,
                               'resultado': insp.resultado, 'fuera_de_rango': insp.fuera_de_rango,
                               'alertas': insp.alertas})
            campo = {'creado': 'n_creados', 'actualizado': 'n_actualizados', 'sin_cambios': 'n_sin_cambios',
                     'conflicto': 'n_conflictos'}[estado]
            setattr(sinc, campo, getattr(sinc, campo) + 1)
        except (Rechazo, KeyError, ValueError) as e:
            resultados.append({'id': str(reg.get('id')), 'estado': 'rechazado', 'motivo': str(e)})
            sinc.n_rechazados += 1
    sinc.terminada_en = timezone.now()
    sinc.estado = 'completa' if sinc.n_rechazados == 0 else ('parcial' if sinc.n_rechazados < len(registros) else 'fallida')
    sinc.save()
    from .alertas import revisar_lotes
    revisar_lotes({r['id'] for r in resultados if r['estado'] != 'rechazado'})
    return sinc, resultados
