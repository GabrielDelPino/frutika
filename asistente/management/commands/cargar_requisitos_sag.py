"""Carga la base de requisitos del SAG desde asistente/datos/requisitos_sag.json (RF-004-10).

Rechaza toda fila sin fuente, sin enlace o sin fecha de consulta, y no carga nada si alguna es inválida.
"""
import json
from datetime import date
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from asistente.models import RequisitoSAG, TEMAS

RUTA = Path(__file__).resolve().parents[2] / 'datos' / 'requisitos_sag.json'
OBLIGATORIOS = ['pais', 'condicion', 'tema', 'titulo', 'texto', 'fuente', 'enlace', 'fecha_consulta']
TEMAS_VALIDOS = {t for t, _ in TEMAS}


def validar(fila, n):
    """Devuelve una lista de errores de la fila n (vacía si está bien)."""
    errores = []
    for campo in OBLIGATORIOS:
        if not str(fila.get(campo, '')).strip():
            errores.append(f'fila {n}: falta {campo}')
    if fila.get('tema') and fila['tema'] not in TEMAS_VALIDOS:
        errores.append(f"fila {n}: tema desconocido {fila['tema']!r}")
    if fila.get('condicion') and fila['condicion'] not in ('fresco', 'congelado'):
        errores.append(f"fila {n}: condición desconocida {fila['condicion']!r}")
    if fila.get('fecha_consulta'):
        try:
            date.fromisoformat(str(fila['fecha_consulta']))
        except ValueError:
            errores.append(f"fila {n}: fecha_consulta inválida {fila['fecha_consulta']!r}")
    return errores


def cargar(filas):
    """Valida todas las filas y las carga en una transacción. Lanza ValueError con los errores si hay alguno."""
    errores = [e for n, fila in enumerate(filas, 1) for e in validar(fila, n)]
    if errores:
        raise ValueError('; '.join(errores))
    with transaction.atomic():
        for fila in filas:
            RequisitoSAG.objects.update_or_create(
                pais=fila['pais'], condicion=fila['condicion'], tema=fila['tema'], titulo=fila['titulo'],
                defaults=dict(texto=fila['texto'], fuente=fila['fuente'], enlace=fila['enlace'],
                              fecha_consulta=date.fromisoformat(str(fila['fecha_consulta'])),
                              palabras_clave=fila.get('palabras_clave', ''), orden=fila.get('orden', 0)))
    return len(filas)


class Command(BaseCommand):
    help = 'Carga o actualiza los requisitos del SAG desde asistente/datos/requisitos_sag.json'

    def add_arguments(self, p):
        p.add_argument('--archivo', default=str(RUTA))

    def handle(self, *a, **o):
        try:
            filas = json.loads(Path(o['archivo']).read_text(encoding='utf-8'))
            n = cargar(filas)
        except (OSError, json.JSONDecodeError, ValueError) as e:
            raise CommandError(f'No se cargó nada: {e}')
        self.stdout.write(f'Requisitos del SAG cargados: {n}')
