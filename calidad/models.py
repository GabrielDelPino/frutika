"""Modelo de datos de calidad. Todas las tablas llevan cliente_id y quedan bajo RLS (migración 0002)."""
import uuid
from django.conf import settings
from django.db import models
from core.models import Cliente

D = dict(max_digits=7, decimal_places=2, null=True, blank=True)


class DelCliente(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT)

    class Meta:
        abstract = True


class Variedad(DelCliente):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=80)

    class Meta:
        unique_together = [('cliente', 'nombre')]
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Mercado(DelCliente):
    """Destino de la fruta con sus tolerancias de defectos y calibre mínimo."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=60)
    inspeccion_sag = models.CharField(max_length=10, choices=[('origen', 'Origen'), ('usda', 'USDA')], default='origen')
    tolerancia_calidad_pct = models.DecimalField(max_digits=5, decimal_places=2)
    tolerancia_condicion_pct = models.DecimalField(max_digits=5, decimal_places=2)
    tolerancia_total_pct = models.DecimalField(max_digits=5, decimal_places=2)
    calibre_min_mm = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    pais_sag = models.CharField('País en la base de requisitos del SAG', max_length=60, blank=True)

    class Meta:
        unique_together = [('cliente', 'nombre')]
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class RangoCalidad(DelCliente):
    PARAMETROS = [('temperatura_c', 'Temperatura (°C)'), ('brix', 'Sólidos solubles (°Brix)'),
                  ('firmeza', 'Firmeza'), ('peso_fruto_g', 'Peso promedio del fruto (g)'),
                  ('calibre_mm', 'Calibre (mm)'), ('bloom_pct', 'Bloom (%)')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variedad = models.ForeignKey(Variedad, on_delete=models.CASCADE, related_name='rangos')
    parametro = models.CharField(max_length=20, choices=PARAMETROS)
    minimo = models.DecimalField(**D)
    maximo = models.DecimalField(**D)
    activo = models.BooleanField(default=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('variedad', 'parametro')]


class TipoDefecto(DelCliente):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    codigo = models.CharField(max_length=10)
    nombre = models.CharField(max_length=60)
    categoria = models.CharField(max_length=10, choices=[('calidad', 'Calidad'), ('condicion', 'Condición')])
    descripcion = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = [('cliente', 'codigo')]
        ordering = ['categoria', 'codigo']

    def __str__(self):
        return f'{self.codigo} {self.nombre}'


class UmbralAlerta(DelCliente):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variedad = models.ForeignKey(Variedad, on_delete=models.CASCADE)
    defectos_pct_max = models.DecimalField(max_digits=5, decimal_places=2)
    activo = models.BooleanField(default=True)


class Lote(DelCliente):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    codigo = models.CharField(max_length=30)
    variedad = models.ForeignKey(Variedad, on_delete=models.PROTECT)
    productor = models.CharField(max_length=120, blank=True)
    csg = models.CharField('Código SAG del productor (CSG)', max_length=20, blank=True)
    guia_despacho = models.CharField(max_length=30, blank=True)
    # Recepción del lote (paso 1 del flujo del packing): la registra el recepcionista antes de la inspección.
    cuartel = models.CharField(max_length=40, blank=True)
    peso_kg = models.DecimalField('Peso del lote (kg)', max_digits=10, decimal_places=2, null=True, blank=True)
    bins = models.PositiveIntegerField('Bins o bandejas recibidos', null=True, blank=True)
    recibido_en = models.DateTimeField(null=True, blank=True)
    recibido_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='lotes_recibidos')
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('cliente', 'codigo')]
        ordering = ['-creado_en']

    def __str__(self):
        return self.codigo


class Sincronizacion(DelCliente):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    dispositivo = models.CharField(max_length=60, blank=True)
    iniciada_en = models.DateTimeField(auto_now_add=True)
    terminada_en = models.DateTimeField(null=True, blank=True)
    n_registros = models.PositiveIntegerField(default=0)
    n_creados = models.PositiveIntegerField(default=0)
    n_actualizados = models.PositiveIntegerField(default=0)
    n_sin_cambios = models.PositiveIntegerField(default=0)
    n_conflictos = models.PositiveIntegerField(default=0)
    n_rechazados = models.PositiveIntegerField(default=0)
    estado = models.CharField(max_length=15, default='en_curso')


class Inspeccion(DelCliente):
    """Muestra inspeccionada. El id se genera en la tablet para que reenviar no duplique."""
    CAMPOS_EDITABLES = ['mercado_id', 'muestra_g', 'temperatura_c', 'brix', 'firmeza', 'peso_fruto_g',
                        'calibre_mm', 'bloom_pct', 'observaciones', 'defectos']
    id = models.UUIDField(primary_key=True, editable=False)
    lote = models.ForeignKey(Lote, on_delete=models.PROTECT, related_name='inspecciones')
    mercado = models.ForeignKey(Mercado, on_delete=models.PROTECT, null=True)
    operario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    dispositivo = models.CharField(max_length=60, blank=True)
    sincronizacion = models.ForeignKey(Sincronizacion, on_delete=models.PROTECT, null=True)
    registrada_en = models.DateTimeField()
    muestra_g = models.DecimalField(max_digits=7, decimal_places=2, default=1000)
    temperatura_c = models.DecimalField(**D)
    brix = models.DecimalField(**D)
    firmeza = models.DecimalField(**D)
    peso_fruto_g = models.DecimalField(**D)
    calibre_mm = models.DecimalField(**D)
    bloom_pct = models.DecimalField(**D)
    observaciones = models.TextField(blank=True)
    defectos_calidad_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    defectos_condicion_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    sin_dano_pct = models.DecimalField(max_digits=5, decimal_places=2, default=100)
    fuera_de_rango = models.BooleanField(default=False)
    alertas = models.JSONField(default=list)
    resultado = models.CharField(max_length=10, default='APROBADO')
    version_actual = models.PositiveIntegerField(default=1)
    campos_ts = models.JSONField(default=dict)
    recibida_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-registrada_en']
        # El panel filtra y ordena por fecha dentro de cada cliente (RLS agrega el filtro por cliente).
        indexes = [models.Index(fields=['cliente', '-registrada_en'], name='insp_cliente_fecha')]


class InspeccionDefecto(DelCliente):
    inspeccion = models.ForeignKey(Inspeccion, on_delete=models.CASCADE, related_name='defectos')
    tipo_defecto = models.ForeignKey(TipoDefecto, on_delete=models.PROTECT)
    gramos = models.DecimalField(max_digits=7, decimal_places=2)

    class Meta:
        unique_together = [('inspeccion', 'tipo_defecto')]


def ruta_foto(instancia, nombre):
    return f'fotos/{instancia.cliente_id}/{instancia.inspeccion_id}/{instancia.id}.jpg'


class Foto(DelCliente):
    id = models.UUIDField(primary_key=True, editable=False)
    inspeccion = models.ForeignKey(Inspeccion, on_delete=models.CASCADE, related_name='fotos')
    archivo = models.FileField(upload_to=ruta_foto, max_length=200)  # la ruta con tres uuid supera los 100 por defecto
    tomada_en = models.DateTimeField()
    bytes = models.PositiveIntegerField(default=0)


class VersionInspeccion(DelCliente):
    inspeccion = models.ForeignKey(Inspeccion, on_delete=models.CASCADE, related_name='versiones')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    numero = models.PositiveIntegerField()
    datos = models.JSONField()
    motivo = models.CharField(max_length=300)
    origen = models.CharField(max_length=10, default='panel')
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('inspeccion', 'numero')]
        ordering = ['numero']


class Conflicto(DelCliente):
    """Cambio concurrente del mismo campo en dos dispositivos: se registra y gana el más reciente."""
    inspeccion = models.ForeignKey(Inspeccion, on_delete=models.CASCADE, related_name='conflictos')
    sincronizacion = models.ForeignKey(Sincronizacion, on_delete=models.PROTECT)
    campo = models.CharField(max_length=30)
    valor_servidor = models.JSONField(null=True)
    valor_recibido = models.JSONField(null=True)
    ganador = models.CharField(max_length=10)
    creado_en = models.DateTimeField(auto_now_add=True)


class Alerta(DelCliente):
    lote = models.ForeignKey(Lote, on_delete=models.CASCADE, related_name='alertas')
    umbral = models.ForeignKey(UmbralAlerta, on_delete=models.CASCADE)
    defectos_pct_lote = models.DecimalField(max_digits=5, decimal_places=2)
    generada_en = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(max_length=15, default='pendiente')


class SugerenciaVision(DelCliente):
    """Sugerencia de madurez hecha en el dispositivo con el modelo de visión (spec 005). Una por inspección.
    Guarda lo sugerido, lo confirmado y la decisión de la persona; el resultado de la inspección se calcula solo
    con lo confirmado (RF-005-06). No guarda recuadros ni fotos adicionales."""
    DECISIONES = [('aceptada', 'Aceptada'), ('corregida', 'Corregida'), ('ignorada', 'Ignorada')]
    G = dict(max_digits=7, decimal_places=2, null=True, blank=True)
    inspeccion = models.OneToOneField(Inspeccion, on_delete=models.CASCADE, primary_key=True, related_name='sugerencia_vision')
    version_modelo = models.CharField(max_length=40)
    piso = models.DecimalField(max_digits=4, decimal_places=3)
    umbral = models.DecimalField(max_digits=4, decimal_places=3)
    n_maduro = models.PositiveIntegerField(default=0)
    n_rojo = models.PositiveIntegerField(default=0)
    n_verde = models.PositiveIntegerField(default=0)
    n_revisar = models.PositiveIntegerField(default=0)
    c01_sugerido_g = models.DecimalField(**G)
    c02_sugerido_g = models.DecimalField(**G)
    c01_final_g = models.DecimalField(**G)
    c02_final_g = models.DecimalField(**G)
    decision = models.CharField(max_length=10, choices=DECISIONES)
    ms = models.PositiveIntegerField(null=True, blank=True)
    creada_en = models.DateTimeField()           # hora del dispositivo
    recibida_en = models.DateTimeField(auto_now=True)
