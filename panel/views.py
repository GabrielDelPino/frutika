"""Panel web de oficina (plantillas de Django). Cada vista fija el cliente con @con_cliente."""
import csv
from datetime import datetime, time
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from calidad import estados, reglas
from calidad.alertas import revisar_lotes
from calidad.models import (Alerta, Conflicto, Inspeccion, Lote, Mercado, RangoCalidad, Sincronizacion, SugerenciaVision,
                            TipoDefecto, UmbralAlerta, Variedad, VersionInspeccion, Foto, InspeccionDefecto)
from calidad.sync import NUMERICOS, foto_de_valores
from core.models import Usuario
from core.rls import con_cliente


class Ingresar(auth_views.LoginView):
    template_name = 'panel/ingresar.html'


@con_cliente('consultar')
def inicio(request):
    if request.user.rol == 'administrador':
        return inicio_jefe(request)
    if request.user.rol == 'gerente':
        return inicio_gerente(request)
    hoy = timezone.localdate()
    desde = timezone.make_aware(datetime.combine(hoy, time.min))
    qs = Inspeccion.objects.all()
    # Inspecciones objetadas que el supervisor todavía no corrige (sin versión hecha desde el panel): lo que requiere atención.
    sin_corregir = qs.filter(resultado='OBJETADO').exclude(versiones__origen='panel')
    atencion = []
    for i in sin_corregir.select_related('lote__variedad', 'operario').order_by('-registrada_en')[:8]:
        motivos = [a['mensaje'] for a in i.alertas if a.get('tipo') == 'mercado']
        atencion.append({'insp': i, 'motivo': motivos[0] if motivos else 'Objetada', 'mas': max(0, len(motivos) - 1)})
    ctx = {
        'hoy': qs.filter(registrada_en__gte=desde).count(),
        'n_sin_corregir': sin_corregir.count(),
        'corregidas': qs.filter(versiones__origen='panel').distinct().count(),
        'n_alertas': Alerta.objects.filter(estado='pendiente').count(),
        'atencion': atencion,
        'alertas': Alerta.objects.filter(estado='pendiente').select_related('lote', 'umbral__variedad')[:6],
        'sincs': Sincronizacion.objects.select_related('usuario').order_by('-iniciada_en')[:4],
        'conflictos': Conflicto.objects.count(),
    }
    return render(request, 'panel/inicio.html', ctx)


def inicio_gerente(request):
    """Inicio del gerente: fruta recibida, aprobación y defectos frecuentes, con filtros por productor, variedad y fecha."""
    f = {k: request.GET.get(k, '').strip() for k in ('productor', 'variedad', 'desde', 'hasta')}
    desde, hasta = parse_date(f['desde']) if f['desde'] else None, parse_date(f['hasta']) if f['hasta'] else None
    lotes_q, insp_q = Q(), Q()
    if f['productor']:
        lotes_q &= Q(productor__icontains=f['productor']) | Q(csg__icontains=f['productor'])
        insp_q &= Q(lote__productor__icontains=f['productor']) | Q(lote__csg__icontains=f['productor'])
    if f['variedad']:
        lotes_q &= Q(variedad_id=f['variedad'])
        insp_q &= Q(lote__variedad_id=f['variedad'])
    recibidos = Lote.objects.filter(lotes_q, recibido_en__isnull=False)
    insps = Inspeccion.objects.filter(insp_q)
    if desde:
        recibidos, insps = recibidos.filter(recibido_en__date__gte=desde), insps.filter(registrada_en__date__gte=desde)
    if hasta:
        recibidos, insps = recibidos.filter(recibido_en__date__lte=hasta), insps.filter(registrada_en__date__lte=hasta)
    alertas_q = Q(estado='pendiente')
    if f['productor']:
        alertas_q &= Q(lote__productor__icontains=f['productor']) | Q(lote__csg__icontains=f['productor'])
    if f['variedad']:
        alertas_q &= Q(lote__variedad_id=f['variedad'])
    alertas_pend = Alerta.objects.filter(alertas_q)
    if desde:
        alertas_pend = alertas_pend.filter(generada_en__date__gte=desde)
    if hasta:
        alertas_pend = alertas_pend.filter(generada_en__date__lte=hasta)
    n_lotes = recibidos.count()
    kilos = recibidos.aggregate(t=Sum('peso_kg'))['t'] or 0
    total = insps.count()
    objetadas = insps.filter(resultado='OBJETADO').count()
    muestra = insps.aggregate(t=Sum('muestra_g'))['t'] or 0
    defectos = []
    if muestra:
        filas = (InspeccionDefecto.objects.filter(inspeccion__in=insps)
                 .values('tipo_defecto__codigo', 'tipo_defecto__nombre').annotate(g=Sum('gramos')).order_by('-g')[:6])
        mayor = filas[0]['g'] if filas else 0
        defectos = [{'codigo': d['tipo_defecto__codigo'], 'nombre': d['tipo_defecto__nombre'],
                     'pct': round(float(d['g']) * 100 / float(muestra), 1), 'ancho': round(float(d['g']) * 100 / float(mayor))}
                    for d in filas]
    productores = (insps.exclude(lote__productor='').values('lote__productor')
                   .annotate(n=Count('id'), obj=Count('id', filter=Q(resultado='OBJETADO'))))
    productores = [{'nombre': p['lote__productor'], 'n': p['n'], 'obj': p['obj'], 'pct': round(100 * p['obj'] / p['n'])}
                   for p in productores]
    productores = sorted(productores, key=lambda p: (-p['obj'], -p['pct']))[:8]
    ctx = {
        'f': f, 'variedades': Variedad.objects.all(), 'n_lotes': n_lotes, 'kilos': f'{kilos:,.0f}'.replace(',', '.'),
        'total': total, 'objetadas': objetadas, 'alertas_pend': alertas_pend.count(),
        'pct_aprob': round(100 * (total - objetadas) / total) if total else None,
        'defectos': defectos, 'productores': productores,
        'filtrado': any(f.values()),
    }
    return render(request, 'panel/inicio_gerente.html', ctx)


def _fmt(x):
    return '—' if x is None else f'{x.normalize():f}'


def inicio_jefe(request):
    """Inicio del jefe de calidad (administrador): cumplimiento por parámetro y destino, y límites vigentes."""
    qs = Inspeccion.objects.all()
    total = qs.count()
    objetadas = qs.filter(resultado='OBJETADO').count()
    fuera = 0
    nombres = dict(RangoCalidad.PARAMETROS)
    por_param = {}
    for alertas in qs.filter(fuera_de_rango=True).values_list('alertas', flat=True):
        rangos_fuera = [a['parametro'] for a in alertas if a.get('tipo') == 'rango']
        fuera += bool(rangos_fuera)
        for p in rangos_fuera:
            por_param[p] = por_param.get(p, 0) + 1
    por_param = [(nombres.get(p, p), n) for p, n in sorted(por_param.items(), key=lambda x: -x[1])]
    por_mercado = (qs.values('mercado__nombre').annotate(n=Count('id'), obj=Count('id', filter=Q(resultado='OBJETADO')))
                   .order_by('-n'))
    rangos = {(r.variedad_id, r.parametro): r for r in RangoCalidad.objects.filter(activo=True)}
    filas = []
    for v in Variedad.objects.all():
        celdas = []
        for p, _ in RangoCalidad.PARAMETROS:
            r = rangos.get((v.id, p))
            celdas.append(f'{_fmt(r.minimo)} a {_fmt(r.maximo)}' if r else '—')
        filas.append((v.nombre, celdas))
    ctx = {
        'total': total, 'objetadas': objetadas, 'fuera': fuera,
        'pct_obj': round(100 * objetadas / total) if total else 0, 'pct_fuera': round(100 * fuera / total) if total else 0,
        'por_param': por_param, 'por_mercado': por_mercado, 'filas': filas,
        'cabeceras': [n for _, n in RangoCalidad.PARAMETROS], 'mercados': Mercado.objects.all(),
    }
    return render(request, 'panel/inicio_jefe.html', ctx)


@con_cliente('consultar')
def inspecciones(request):
    qs = Inspeccion.objects.select_related('lote__variedad', 'mercado', 'operario')
    f = request.GET
    if f.get('lote'):
        qs = qs.filter(lote__codigo__icontains=f['lote'].strip())
    if f.get('variedad'):
        qs = qs.filter(lote__variedad_id=f['variedad'])
    if f.get('productor'):
        qs = qs.filter(Q(lote__productor__icontains=f['productor']) | Q(lote__csg__icontains=f['productor']))
    if f.get('resultado'):
        qs = qs.filter(resultado=f['resultado'])
    if f.get('desde'):
        qs = qs.filter(registrada_en__date__gte=f['desde'])
    if f.get('hasta'):
        qs = qs.filter(registrada_en__date__lte=f['hasta'])
    return render(request, 'panel/inspecciones.html', {'inspecciones': qs[:300], 'variedades': Variedad.objects.all(), 'f': f})


@con_cliente('consultar')
def lotes(request):
    """Lotes con su estado (recibido, inspeccionado, revisado) y, aparte, el resultado de su última inspección."""
    f = {k: request.GET.get(k, '').strip() for k in ('lote', 'productor', 'variedad', 'estado')}
    qs = Lote.objects.select_related('variedad')
    if f['lote']:
        qs = qs.filter(codigo__icontains=f['lote'])
    if f['variedad']:
        qs = qs.filter(variedad_id=f['variedad'])
    if f['productor']:
        qs = qs.filter(Q(productor__icontains=f['productor']) | Q(csg__icontains=f['productor']))
    filas = []
    for l in estados.anotar(qs).order_by('-creado_en')[:500]:
        l.estado = estados.estado_de(l.n_insp, l.n_rev)
        l.estado_texto = estados.ETIQUETAS[l.estado]
        filas.append(l)
    conteo = {e: sum(1 for l in filas if l.estado == e) for e in estados.ETIQUETAS}
    if f['estado'] in estados.ETIQUETAS:
        filas = [l for l in filas if l.estado == f['estado']]
    return render(request, 'panel/lotes.html', {
        'lotes': filas, 'f': f, 'variedades': Variedad.objects.all(), 'conteo': conteo,
        'etiquetas': estados.ETIQUETAS})


ETIQUETAS_CAMPO = {'mercado_id': 'Destino', 'muestra_g': 'Muestra (g)', 'temperatura_c': 'Temperatura (°C)', 'brix': 'Brix',
                   'firmeza': 'Firmeza', 'peso_fruto_g': 'Peso del fruto (g)', 'calibre_mm': 'Calibre (mm)',
                   'bloom_pct': 'Bloom (%)', 'observaciones': 'Observaciones'}


def _legible(v):
    """Valor guardado en una versión, escrito para una persona (sin ceros de más ni identificadores)."""
    if v in (None, ''):
        return '—'
    try:
        return f"{Decimal(str(v)).normalize():f}".replace('.', ',')
    except Exception:
        return str(v)


def cambios_de_versiones(insp):
    """Para cada versión guardada, lista lo que cambió: «antes → después». La versión N guarda los valores de antes de la
    corrección; lo «después» es la versión siguiente o, para la última, el estado actual."""
    versiones = list(insp.versiones.select_related('usuario'))
    tipos = {str(t.id): f'{t.codigo} {t.nombre}' for t in TipoDefecto.objects.all()}
    mercados = {str(m.id): m.nombre for m in Mercado.objects.all()}
    estados = [v.datos or {} for v in versiones] + [foto_de_valores(insp)]
    for i, v in enumerate(versiones):
        antes, despues, lista = estados[i], estados[i + 1], []
        for campo, etiqueta in ETIQUETAS_CAMPO.items():
            a, d = antes.get(campo), despues.get(campo)
            if campo == 'mercado_id':
                a, d = mercados.get(str(a)) if a else None, mercados.get(str(d)) if d else None
            if campo in ('mercado_id', 'observaciones'):
                a, d = (a or '—'), (d or '—')
            else:
                a, d = _legible(a), _legible(d)
            if a != d:
                lista.append(f'{etiqueta}: {a} → {d}')
        da, dd = dict(antes.get('defectos') or []), dict(despues.get('defectos') or [])
        for tid in sorted(set(da) | set(dd), key=lambda x: tipos.get(x, x)):
            if _legible(da.get(tid)) != _legible(dd.get(tid)):
                g = lambda x: '—' if x is None else _legible(x) + ' g'
                lista.append(f'{tipos.get(tid, "Defecto")}: {g(da.get(tid))} → {g(dd.get(tid))}')
        v.cambios = lista
    return versiones


@con_cliente('consultar')
def detalle(request, pk):
    insp = get_object_or_404(Inspeccion.objects.select_related('lote__variedad', 'mercado', 'operario'), pk=pk)
    return render(request, 'panel/detalle.html', {
        'i': insp, 'defectos': insp.defectos.select_related('tipo_defecto'), 'fotos': insp.fotos.all(),
        'versiones': cambios_de_versiones(insp), 'conflictos': insp.conflictos.all(),
        'sug': SugerenciaVision.objects.filter(inspeccion=insp).first(),   # spec 005, RF-005-10
        'motivos': [a for a in insp.alertas if a.get('tipo') == 'mercado'],   # por qué quedó OBJETADO
        'alertas_rango': [a for a in insp.alertas if a.get('tipo') != 'mercado'],
        'puede_corregir': request.user.puede('corregir')})


@con_cliente('corregir')
def corregir(request, pk):
    insp = get_object_or_404(Inspeccion.objects.select_related('lote__variedad'), pk=pk)
    tipos = TipoDefecto.objects.all()
    gramos = {d.tipo_defecto_id: d.gramos for d in insp.defectos.all()}
    if request.method == 'POST':
        motivo = request.POST.get('motivo', '').strip()
        if not motivo:
            messages.error(request, 'El motivo de la corrección es obligatorio.')
        else:
            try:
                with transaction.atomic():
                    antes = foto_de_valores(insp)
                    ahora = timezone.now().isoformat()
                    for k in NUMERICOS:
                        v = request.POST.get(k, '').strip()
                        setattr(insp, k, Decimal(v) if v else None)
                    insp.mercado_id = request.POST.get('mercado_id') or None
                    insp.observaciones = request.POST.get('observaciones', '')
                    insp.defectos.all().delete()
                    for t in tipos:
                        v = request.POST.get(f'def_{t.id}', '').strip()
                        if v and Decimal(v) > 0:
                            insp.defectos.create(cliente_id=insp.cliente_id, tipo_defecto=t, gramos=Decimal(v))
                    reglas.evaluar_inspeccion(insp)
                    despues = foto_de_valores(insp)
                    if despues == antes:
                        raise ValueError('No hay cambios que guardar.')
                    for campo in Inspeccion.CAMPOS_EDITABLES:
                        if antes[campo] != despues[campo]:
                            insp.campos_ts[campo] = ahora
                            insp.campos_ts[f'_disp_{campo}'] = 'panel'
                    VersionInspeccion.objects.create(cliente_id=insp.cliente_id, inspeccion=insp, usuario=request.user,
                                                     numero=insp.version_actual, datos=antes, motivo=motivo[:300])
                    insp.version_actual += 1
                    insp.save()
                    revisar_lotes([insp.id])
                messages.success(request, f'Corrección guardada como versión {insp.version_actual}.')
                return redirect('detalle', pk=insp.pk)
            except (ValueError, InvalidOperation) as e:
                messages.error(request, f'No se guardó: {e}')
    return render(request, 'panel/corregir.html', {
        'i': insp, 'mercados': Mercado.objects.all(),
        'tipos': [(t, gramos.get(t.id, '')) for t in tipos]})


@con_cliente('consultar')
def alertas(request):
    if request.method == 'POST' and request.user.puede('corregir'):
        Alerta.objects.filter(id=request.POST.get('alerta')).update(estado='revisada')
        return redirect('alertas')
    return render(request, 'panel/alertas.html', {
        'alertas': Alerta.objects.select_related('lote__variedad', 'umbral').order_by('estado', '-generada_en')})


def _texto(d):
    return f"{d.normalize():f}".replace('.', ',')


def _limite(txt, nombre, cual):
    """Límite escrito en el formulario de rangos: vacío = sin límite; acepta coma o punto decimal."""
    txt = txt.strip().replace(',', '.')
    if not txt:
        return None
    try:
        v = Decimal(txt)
    except InvalidOperation:
        raise ValueError(f'{nombre}: «{txt.replace(".", ",")}» no es un número') from None
    if not v.is_finite():
        raise ValueError(f'{nombre}: «{txt}» no es un número')
    return v


@con_cliente('configurar')
def rangos(request):
    variedad = Variedad.objects.filter(id=request.GET.get('variedad')).first() or Variedad.objects.first()
    if request.method == 'POST' and variedad:
        try:
            with transaction.atomic():
                for p, nombre in RangoCalidad.PARAMETROS:
                    mn, mx = (_limite(request.POST.get(f'{p}_{x}', ''), nombre, x) for x in ('min', 'max'))
                    if mn is not None and mx is not None and mn > mx:
                        raise ValueError(f'{nombre}: el mínimo ({_texto(mn)}) no puede ser mayor que el máximo ({_texto(mx)})')
                    RangoCalidad.objects.update_or_create(cliente_id=request.user.cliente_id, variedad=variedad, parametro=p,
                                                          defaults={'minimo': mn, 'maximo': mx, 'activo': mn is not None or mx is not None})
            messages.success(request, f'Rangos de {variedad} guardados. Las tablets los reciben en su próxima sincronización.')
        except (ValueError, InvalidOperation) as e:
            messages.error(request, f'No se guardó: {e}')
    actuales = {r.parametro: r for r in RangoCalidad.objects.filter(variedad=variedad)} if variedad else {}
    filas = [(p, nombre, actuales.get(p)) for p, nombre in RangoCalidad.PARAMETROS]
    return render(request, 'panel/rangos.html', {'variedades': Variedad.objects.all(), 'variedad': variedad,
                                                 'filas': filas, 'mercados': Mercado.objects.all()})


# ---------------------------------------------------------------- UC-18: umbrales de alerta

def _porcentaje(txt, nombre):
    """Umbral escrito en el formulario: número entre 0 y 100 (más de 0); acepta coma o punto decimal."""
    txt = txt.strip().replace(',', '.')
    if not txt:
        raise ValueError(f'{nombre}: escriba el porcentaje máximo de defectos')
    try:
        v = Decimal(txt)
    except InvalidOperation:
        raise ValueError(f'{nombre}: «{txt.replace(".", ",")}» no es un número') from None
    if not v.is_finite() or not (0 < v <= 100):
        raise ValueError(f'{nombre}: el umbral debe ser mayor que 0 y no superar 100 %')
    return v.quantize(Decimal('0.01'))


@con_cliente('configurar')
def umbrales(request):
    """El administrador define, por variedad, el porcentaje de defectos de un lote sobre el cual se genera una alerta."""
    variedades = list(Variedad.objects.all())
    actuales = {}
    for u in UmbralAlerta.objects.order_by('id'):
        actuales.setdefault(u.variedad_id, u)
    if request.method == 'POST':
        try:
            with transaction.atomic():
                for v in variedades:
                    txt = request.POST.get(f'umbral_{v.id}', '')
                    activo = request.POST.get(f'activo_{v.id}') == 'on'
                    u = actuales.get(v.id)
                    if not txt.strip() and u is None and not activo:
                        continue   # variedad sin umbral y sin pedir uno
                    valor = _porcentaje(txt, v.nombre)
                    if u is None:
                        UmbralAlerta.objects.create(cliente_id=request.user.cliente_id, variedad=v, defectos_pct_max=valor, activo=activo)
                    else:
                        UmbralAlerta.objects.filter(pk=u.pk).update(defectos_pct_max=valor, activo=activo)
            messages.success(request, 'Umbrales de alerta guardados. Se aplican a los lotes desde la próxima inspección que se sincronice.')
            return redirect('umbrales')
        except ValueError as e:
            messages.error(request, f'No se guardó: {e}')
    filas = [(v, actuales.get(v.id)) for v in variedades]
    return render(request, 'panel/umbrales.html', {'filas': filas})


# ---------------------------------------------------------------- UC-19: usuarios y roles

ROLES = Usuario.Rol.choices


def _usuarios_del_cliente(request):
    """Los usuarios no tienen RLS: el aislamiento entre clientes se aplica aquí, filtrando por el cliente de quien administra."""
    return Usuario.objects.filter(cliente_id=request.user.cliente_id)


def _clave_valida(clave, clave2, usuario=None):
    if clave != clave2:
        raise ValueError('las dos contraseñas no coinciden')
    try:
        validate_password(clave, usuario)
    except ValidationError as e:
        raise ValueError(' '.join(e.messages)) from None


@con_cliente('configurar')
def usuarios(request):
    lista = _usuarios_del_cliente(request).order_by('-is_active', 'rol', 'username')
    return render(request, 'panel/usuarios.html', {'usuarios': lista})


@con_cliente('configurar')
def usuario_nuevo(request):
    datos = {'username': '', 'first_name': '', 'last_name': '', 'email': '', 'rol': 'operario'}
    if request.method == 'POST':
        datos = {k: request.POST.get(k, '').strip() for k in datos}
        try:
            if datos['rol'] not in dict(ROLES):
                raise ValueError('elija uno de los cinco roles de la lista')
            u = Usuario(username=datos['username'], first_name=datos['first_name'], last_name=datos['last_name'],
                        email=datos['email'], rol=datos['rol'], cliente_id=request.user.cliente_id)
            try:
                u.full_clean(exclude=['password'])
            except ValidationError as e:
                raise ValueError(' '.join(m for ms in e.message_dict.values() for m in ms)) from None
            _clave_valida(request.POST.get('clave', ''), request.POST.get('clave2', ''), u)
            u.set_password(request.POST['clave'])
            u.save()
            messages.success(request, f'Usuario «{u.username}» creado con el rol {u.get_rol_display()}.')
            return redirect('usuarios')
        except ValueError as e:
            messages.error(request, f'No se creó: {e}')
    return render(request, 'panel/usuario_form.html', {'u': None, 'datos': datos, 'roles': ROLES})


@con_cliente('configurar')
def usuario_editar(request, pk):
    u = get_object_or_404(_usuarios_del_cliente(request), pk=pk)
    propio = u.pk == request.user.pk
    if request.method == 'POST':
        accion = request.POST.get('accion', 'datos')
        try:
            if accion == 'clave':
                _clave_valida(request.POST.get('clave', ''), request.POST.get('clave2', ''), u)
                u.set_password(request.POST['clave'])
                u.save(update_fields=['password'])
                messages.success(request, f'Contraseña de «{u.username}» restablecida.')
            else:
                rol = request.POST.get('rol', u.rol)
                activo = request.POST.get('activo') == 'on'
                if rol not in dict(ROLES):
                    raise ValueError('elija uno de los cinco roles de la lista')
                # Quien administra no puede degradarse ni desactivarse: así el packing siempre conserva un administrador activo.
                if propio and (rol != u.rol or not activo):
                    raise ValueError('no puede cambiar su propio rol ni desactivar su propia cuenta; pídaselo a otro administrador')
                u.first_name = request.POST.get('first_name', '').strip()
                u.last_name = request.POST.get('last_name', '').strip()
                u.email = request.POST.get('email', '').strip()
                u.rol, u.is_active = rol, activo
                try:
                    u.full_clean(exclude=['password'])
                except ValidationError as e:
                    raise ValueError(' '.join(m for ms in e.message_dict.values() for m in ms)) from None
                u.save(update_fields=['first_name', 'last_name', 'email', 'rol', 'is_active'])
                messages.success(request, f'Usuario «{u.username}» actualizado: {u.get_rol_display()}, {"activo" if u.is_active else "desactivado"}.')
            return redirect('usuario_editar', pk=u.pk)
        except ValueError as e:
            messages.error(request, f'No se guardó: {e}')
    return render(request, 'panel/usuario_form.html', {'u': u, 'propio': propio, 'datos': None, 'roles': ROLES})


@con_cliente('consultar')
def trazabilidad(request):
    codigo = request.GET.get('lote', '').strip().upper()
    lote = Lote.objects.select_related('variedad').filter(codigo=codigo).first() if codigo else None
    insps = lote.inspecciones.select_related('mercado', 'operario').prefetch_related('defectos__tipo_defecto', 'fotos', 'versiones') if lote else []
    if lote and request.GET.get('formato') == 'csv':
        r = HttpResponse(content_type='text/csv; charset=utf-8')
        r['Content-Disposition'] = f'attachment; filename="trazabilidad_{lote.codigo}.csv"'
        w = csv.writer(r, delimiter=';')
        w.writerow(['lote', 'productor', 'csg', 'guia', 'variedad', 'cuartel', 'peso_kg', 'bins', 'recibido_en', 'recibido_por',
                    'estado_lote', 'inspeccion', 'registrada_en', 'operario', 'dispositivo',
                    'mercado', 'calidad_pct', 'condicion_pct', 'resultado', 'version', 'fotos'])
        recibido_en = timezone.localtime(lote.recibido_en).isoformat() if lote.recibido_en else ''
        recibido_por = lote.recibido_por.get_full_name() or lote.recibido_por.username if lote.recibido_por else ''
        estado_lote = estados.ETIQUETAS[estados.estado_del_lote(lote)]
        for i in insps:
            w.writerow([lote.codigo, lote.productor, lote.csg, lote.guia_despacho, lote.variedad.nombre,
                        lote.cuartel, lote.peso_kg if lote.peso_kg is not None else '', lote.bins if lote.bins is not None else '',
                        recibido_en, recibido_por, estado_lote, i.id,
                        timezone.localtime(i.registrada_en).isoformat(), i.operario.username, i.dispositivo,
                        i.mercado.nombre if i.mercado else '', i.defectos_calidad_pct, i.defectos_condicion_pct,
                        i.resultado, i.version_actual, i.fotos.count()])
        return r
    estado = estados.estado_del_lote(lote) if lote else None
    return render(request, 'panel/trazabilidad.html', {'lote': lote, 'insps': insps, 'codigo': codigo,
                                                       'lotes': Lote.objects.all()[:30], 'estado': estado,
                                                       'estado_texto': estados.ETIQUETAS.get(estado)})


@con_cliente('consultar')
def foto(request, pk):
    """Las fotos solo se entregan a usuarios del mismo cliente (RLS filtra la consulta)."""
    f = get_object_or_404(Foto, pk=pk)
    return FileResponse(f.archivo.open('rb'), content_type='image/jpeg')
