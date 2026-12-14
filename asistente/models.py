"""Datos del asistente (spec 004).

RequisitoSAG es una base de referencia pública, común a todos los clientes (D-007): no lleva cliente_id
ni RLS. ConsultaAsistente sí es del cliente y queda bajo RLS como las demás tablas de negocio.
"""
import uuid
from django.conf import settings
from django.db import models
from django.db.models import CheckConstraint, Q
from calidad.models import DelCliente

TEMAS = [
    ('inspeccion', 'Inspección y condición de ingreso'), ('muestreo', 'Muestreo'), ('tratamiento', 'Tratamiento'),
    ('declaracion_adicional', 'Declaración adicional'), ('etiquetado', 'Etiquetado y envase'),
    ('region_huerto', 'Región o huerto'), ('registro', 'Registro de huertos y empacadoras'),
    ('plagas', 'Plagas cuarentenarias'), ('mosca_fruta', 'Mosca de la fruta'), ('transporte', 'Transporte'),
]


class RequisitoSAG(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pais = models.CharField(max_length=60)
    condicion = models.CharField(max_length=10, choices=[('fresco', 'Fresco'), ('congelado', 'Congelado')], default='fresco')
    tema = models.CharField(max_length=30, choices=TEMAS)
    titulo = models.CharField(max_length=160)
    texto = models.TextField()
    fuente = models.CharField('Documento fuente', max_length=200)
    enlace = models.URLField(max_length=300)
    fecha_consulta = models.DateField()
    palabras_clave = models.TextField(blank=True)
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['pais', 'condicion', 'orden']
        unique_together = [('pais', 'condicion', 'tema', 'titulo')]
        constraints = [
            CheckConstraint(condition=~Q(fuente=''), name='requisito_con_fuente'),
            CheckConstraint(condition=~Q(texto=''), name='requisito_con_texto'),
        ]

    def __str__(self):
        return self.titulo


class ConsultaAsistente(DelCliente):
    TIPOS = [('sag', 'Requisito SAG'), ('datos', 'Datos del packing'), ('rechazo', 'Fuera de alcance')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    pregunta = models.CharField(max_length=500)
    tipo = models.CharField(max_length=10, choices=TIPOS)
    respondio = models.BooleanField(help_text='Falso si el asistente se abstuvo o rechazó.')
    requisitos = models.JSONField(default=list, help_text='Identificadores de las filas de requisitos usadas.')
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creada_en']
