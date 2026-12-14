import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models


class Cliente(models.Model):
    """Packing o empresa que usa Frutika. Todo dato operativo pertenece a un cliente."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=120)
    rut = models.CharField(max_length=12, unique=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Usuario(AbstractUser):
    class Rol(models.TextChoices):
        RECEPCIONISTA = 'recepcionista', 'Recepcionista'
        OPERARIO = 'operario', 'Operario de control de calidad'
        SUPERVISOR = 'supervisor', 'Supervisor de calidad'
        GERENTE = 'gerente', 'Gerente'
        ADMINISTRADOR = 'administrador', 'Jefe de calidad (administrador)'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, null=True, blank=True, related_name='usuarios')
    rol = models.CharField(max_length=15, choices=Rol.choices, default=Rol.OPERARIO)

    def puede(self, accion):
        permisos = {
            'recibir': {'recepcionista'},
            'registrar': {'operario', 'supervisor'},
            'consultar': {'supervisor', 'gerente', 'administrador'},
            'corregir': {'supervisor'},
            'configurar': {'administrador'},
            'asistente': {'supervisor', 'gerente', 'administrador'},
        }
        return self.is_active and self.cliente_id is not None and self.rol in permisos.get(accion, set())
