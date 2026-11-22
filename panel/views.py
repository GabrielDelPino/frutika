"""Panel web de oficina (plantillas de Django). Cada vista fija el cliente con @con_cliente."""
import csv
from datetime import datetime, time
from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.db import transaction
from django.db.models import Count, Q
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from calidad import reglas
from calidad.alertas import revisar_lotes
from calidad.models import (Alerta, Conflicto, Inspeccion, Lote, Mercado, RangoCalidad, Sincronizacion,
                            TipoDefecto, Variedad, VersionInspeccion, Foto)
from calidad.sync import NUMERICOS, foto_de_valores
from core.rls import con_cliente


class Ingresar(auth_views.LoginView):
    template_name = 'panel/ingresar.html'


@con_cliente('consultar')
def inicio(request):
    hoy = timezone.localdate()
    desde = timezone.make_aware(datetime.combine(hoy, time.min))
    qs = Inspeccion.objects.all()
    ctx = {
        'hoy': qs.filter(registrada_en__gte=desde).aggregate(
            total=Count('id'), objetadas=Count('id', filter=Q(resultado='OBJETADO')),
            fuera=Count('id', filter=Q(fuera_de_rango=True))),
        'total': qs.count(),
        'alertas': Alerta.objects.filter(estado='pendiente').select_related('lote', 'umbral__variedad')[:10],
        'ultimas': qs.select_related('lote__variedad', 'mercado', 'operario')[:10],
        'sincs': Sincronizacion.objects.select_related('usuario').order_by('-iniciada_en')[:5],
        'conflictos': Conflicto.objects.count(),
    }
    return render(request, 'panel/inicio.html', ctx)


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
def detalle(request, pk):
    insp = get_object_or_404(Inspeccion.objects.select_related('lote__variedad', 'mercado', 'operario'), pk=pk)
    return render(request, 'panel/detalle.html', {
        'i': insp, 'defectos': insp.defectos.select_related('tipo_defecto'), 'fotos': insp.fotos.all(),
        'versiones': insp.versiones.select_related('usuario'), 'conflictos': insp.conflictos.all(),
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


@con_cliente('configurar')
def rangos(request):
    variedad = Variedad.objects.filter(id=request.GET.get('variedad')).first() or Variedad.objects.first()
    if request.method == 'POST' and variedad:
        try:
            with transaction.atomic():
                for p, _ in RangoCalidad.PARAMETROS:
                    mn, mx = request.POST.get(f'{p}_min', '').strip(), request.POST.get(f'{p}_max', '').strip()
                    mn, mx = (Decimal(mn) if mn else None), (Decimal(mx) if mx else None)
                    if mn is not None and mx is not None and mn > mx:
                        raise ValueError(f'En {p} el mínimo es mayor que el máximo')
                    RangoCalidad.objects.update_or_create(cliente_id=request.user.cliente_id, variedad=variedad, parametro=p,
                                                          defaults={'minimo': mn, 'maximo': mx, 'activo': mn is not None or mx is not None})
            messages.success(request, f'Rangos de {variedad} guardados. Las tablets los reciben en su próxima sincronización.')
        except (ValueError, InvalidOperation) as e:
            messages.error(request, f'No se guardó: {e}')
    actuales = {r.parametro: r for r in RangoCalidad.objects.filter(variedad=variedad)} if variedad else {}
    filas = [(p, nombre, actuales.get(p)) for p, nombre in RangoCalidad.PARAMETROS]
    return render(request, 'panel/rangos.html', {'variedades': Variedad.objects.all(), 'variedad': variedad,
                                                 'filas': filas, 'mercados': Mercado.objects.all()})


@con_cliente('consultar')
def trazabilidad(request):
    codigo = request.GET.get('lote', '').strip().upper()
    lote = Lote.objects.select_related('variedad').filter(codigo=codigo).first() if codigo else None
    insps = lote.inspecciones.select_related('mercado', 'operario').prefetch_related('defectos__tipo_defecto', 'fotos', 'versiones') if lote else []
    if lote and request.GET.get('formato') == 'csv':
        r = HttpResponse(content_type='text/csv; charset=utf-8')
        r['Content-Disposition'] = f'attachment; filename="trazabilidad_{lote.codigo}.csv"'
        w = csv.writer(r, delimiter=';')
        w.writerow(['lote', 'productor', 'csg', 'guia', 'variedad', 'inspeccion', 'registrada_en', 'operario', 'dispositivo',
                    'mercado', 'calidad_pct', 'condicion_pct', 'resultado', 'version', 'fotos'])
        for i in insps:
            w.writerow([lote.codigo, lote.productor, lote.csg, lote.guia_despacho, lote.variedad.nombre, i.id,
                        timezone.localtime(i.registrada_en).isoformat(), i.operario.username, i.dispositivo,
                        i.mercado.nombre if i.mercado else '', i.defectos_calidad_pct, i.defectos_condicion_pct,
                        i.resultado, i.version_actual, i.fotos.count()])
        return r
    return render(request, 'panel/trazabilidad.html', {'lote': lote, 'insps': insps, 'codigo': codigo,
                                                       'lotes': Lote.objects.all()[:30]})


@con_cliente('consultar')
def foto(request, pk):
    """Las fotos solo se entregan a usuarios del mismo cliente (RLS filtra la consulta)."""
    f = get_object_or_404(Foto, pk=pk)
    return FileResponse(f.archivo.open('rb'), content_type='image/jpeg')
