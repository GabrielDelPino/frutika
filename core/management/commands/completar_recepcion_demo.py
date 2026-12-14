"""Completa con datos de recepción (peso, bins, cuartel) los lotes de una base de demostración que ya existía.
Uso: python manage.py completar_recepcion_demo
Solo toca lotes sin recepción registrada; sirve para que el resumen del gerente muestre kilogramos y lotes recibidos."""
from django.core.management.base import BaseCommand
from django.db import transaction
from core.models import Cliente, Usuario
from core.rls import fijar_cliente
from .cargar_demo import completar_recepcion


class Command(BaseCommand):
    help = 'Agrega peso, bins y cuartel a los lotes de demostración que no tienen recepción'

    def handle(self, *a, **o):
        for c in Cliente.objects.all():
            with transaction.atomic():   # el filtro por cliente (RLS) solo vale dentro de una transacción
                fijar_cliente(c.id)
                recepcionista = Usuario.objects.filter(rol='recepcionista').order_by('username').first()
                n = completar_recepcion(recepcionista)
            self.stdout.write(f'{c.nombre}: {n} lotes completados')
