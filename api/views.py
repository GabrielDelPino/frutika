"""API para la aplicación de terreno. Toda vista fija el cliente del usuario para que RLS aísle los datos."""
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.response import Response
from rest_framework.views import APIView
from asistente.resumen import resumen_destino
from datetime import timedelta
from calidad.models import Foto, Inspeccion, Lote, Mercado, RangoCalidad, TipoDefecto, Variedad
from calidad.sync import foto_de_valores, sincronizar
from calidad import estados
from calidad.recepcion import recibir_lotes
from core.rls import fijar_cliente


class VistaCliente(APIView):
    accion = 'registrar'
    acciones = None   # si se indica, basta con que el rol tenga una de estas acciones

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not any(request.user.puede(a) for a in (self.acciones or (self.accion,))):
            self.permission_denied(request, message='Su rol no permite esta acción.')
        fijar_cliente(request.user.cliente_id)


class Ingresar(ObtainAuthToken):
    authentication_classes = []
    def post(self, request, *args, **kwargs):
        s = self.serializer_class(data=request.data, context={'request': request})
        s.is_valid(raise_exception=True)
        u = s.validated_data['user']
        if not (u.puede('registrar') or u.puede('recibir')):
            return Response({'detail': 'Solo recepcionistas, operarios y supervisores usan la aplicación de terreno.'},
                            status=403)
        token, _ = Token.objects.get_or_create(user=u)
        return Response({'token': token.key, 'usuario': u.get_full_name() or u.username, 'rol': u.rol,
                         'cliente': u.cliente.nombre})


class Catalogo(VistaCliente):
    """Lo que la tablet descarga para trabajar sin conexión: variedades, rangos, mercados, defectos y lotes recibidos."""
    acciones = ('registrar', 'recibir')

    def get(self, request):
        sag = {}   # resumen del SAG por país, calculado una vez (la base de requisitos es común a todos los clientes)

        def requisitos(m):
            pais = (m.pais_sag or m.nombre).strip().lower()   # sin pais_sag se prueba con el nombre del destino
            if pais not in sag:
                sag[pais] = resumen_destino(pais)
            return sag[pais]
        rangos = {}
        for r in RangoCalidad.objects.filter(activo=True):
            rangos.setdefault(str(r.variedad_id), {})[r.parametro] = [
                str(r.minimo) if r.minimo is not None else None, str(r.maximo) if r.maximo is not None else None]
        return Response({
            'generado_en': timezone.now().isoformat(),
            'variedades': [{'id': str(v.id), 'nombre': v.nombre} for v in Variedad.objects.all()],
            'rangos': rangos,
            'mercados': [{'id': str(m.id), 'nombre': m.nombre, 'inspeccion_sag': m.inspeccion_sag,
                          'tolerancia_calidad_pct': str(m.tolerancia_calidad_pct),
                          'tolerancia_condicion_pct': str(m.tolerancia_condicion_pct),
                          'tolerancia_total_pct': str(m.tolerancia_total_pct),
                          'calibre_min_mm': str(m.calibre_min_mm) if m.calibre_min_mm is not None else None,
                          'requisitos_sag': requisitos(m)}
                         for m in Mercado.objects.all()],
            'defectos': [{'id': str(t.id), 'codigo': t.codigo, 'nombre': t.nombre, 'categoria': t.categoria}
                         for t in TipoDefecto.objects.all()],
            # Lotes recibidos en los últimos 3 días: el operario los elige al inspeccionar, en vez de digitarlos.
            'lotes': [{'codigo': l.codigo, 'variedad_id': str(l.variedad_id), 'productor': l.productor, 'csg': l.csg,
                       'guia_despacho': l.guia_despacho, 'cuartel': l.cuartel,
                       'peso_kg': str(l.peso_kg) if l.peso_kg is not None else None, 'bins': l.bins,
                       'recibido_en': l.recibido_en.isoformat(), 'estado': estados.estado_de(l.n_insp, l.n_rev)}
                      for l in estados.anotar(Lote.objects.filter(recibido_en__gte=timezone.now() - timedelta(days=3)))
                      .order_by('-recibido_en')[:100]],
        })


class Sincronizar(VistaCliente):
    def post(self, request):
        registros = request.data.get('registros')
        if not isinstance(registros, list) or len(registros) > 200:
            return Response({'detail': 'Se esperan entre 1 y 200 registros.'}, status=400)
        sinc, res = sincronizar(request.user, registros, str(request.data.get('dispositivo', ''))[:60])
        return Response({'sincronizacion': str(sinc.id), 'estado': sinc.estado, 'resultados': res})


class Recepciones(VistaCliente):
    """El recepcionista registra la llegada de lotes (guía, peso, bins, cuartel). Es idempotente por código de lote."""
    accion = 'recibir'

    def post(self, request):
        recepciones = request.data.get('recepciones')
        if not isinstance(recepciones, list) or not 1 <= len(recepciones) <= 200:
            return Response({'detail': 'Se esperan entre 1 y 200 recepciones.'}, status=400)
        return Response({'resultados': recibir_lotes(request.user, recepciones)})


class SubirFoto(VistaCliente):
    def post(self, request):
        fid, iid, archivo = request.data.get('id'), request.data.get('inspeccion_id'), request.FILES.get('archivo')
        if not (fid and iid and archivo):
            return Response({'detail': 'Faltan id, inspeccion_id o archivo.'}, status=400)
        if archivo.size > 5 * 1024 * 1024 or archivo.content_type not in ('image/jpeg', 'image/png', 'image/webp'):
            return Response({'detail': 'Solo imágenes JPEG, PNG o WebP de hasta 5 MB.'}, status=400)
        if Foto.objects.filter(id=fid).exists():
            return Response({'id': fid, 'estado': 'sin_cambios'})
        insp = Inspeccion.objects.filter(id=iid).first()
        if insp is None:
            return Response({'detail': 'La inspección aún no está sincronizada.'}, status=409)
        Foto.objects.create(id=fid, cliente_id=insp.cliente_id, inspeccion=insp, archivo=archivo,
                            tomada_en=request.data.get('tomada_en') or timezone.now(), bytes=archivo.size)
        return Response({'id': fid, 'estado': 'creado'}, status=status.HTTP_201_CREATED)


class Conciliacion(VistaCliente):
    """Estado de los registros en el servidor para compararlo con la copia local de la tablet."""
    def get(self, request):
        qs = Inspeccion.objects.prefetch_related('defectos', 'fotos').select_related('lote')
        disp = request.query_params.get('dispositivo')
        if disp:
            qs = qs.filter(dispositivo=disp)
        return Response([{'id': str(i.id), 'version': i.version_actual, 'lote': i.lote.codigo,
                          'registrada_en': i.registrada_en.isoformat(),
                          'dispositivo': i.dispositivo, 'valores': foto_de_valores(i),
                          'fotos': [str(f.id) for f in i.fotos.all()]} for i in qs])
