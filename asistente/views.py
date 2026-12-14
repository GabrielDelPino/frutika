from django.shortcuts import render
from core.rls import con_cliente
from . import motor
from .models import ConsultaAsistente

EJEMPLOS = [
    '¿Qué debe decir la etiqueta de una caja para Corea?',
    '¿Qué inspección necesita el arándano para Estados Unidos?',
    '¿Cuántas cajas se muestrean para China?',
    '¿Cuántos lotes se objetaron hoy?',
    '¿Cuál fue el defecto más frecuente esta semana?',
]


@con_cliente('asistente')
def asistente(request):
    """Formulario de consulta (RF-004-03, 06, 09, 11). El permiso y el cliente los fija con_cliente; consultar()
    vuelve a validarlos y registra la consulta. La consulta cambia datos (registro), por eso va por POST."""
    ctx = {'ejemplos': EJEMPLOS, 'maximo': motor.MAX_PREGUNTA, 'alcance': motor.ALCANCE}
    if request.method == 'POST':
        pregunta = request.POST.get('pregunta', '')
        ctx['pregunta'] = pregunta
        ctx['respuesta'] = motor.consultar(request.user, pregunta)
    ctx['recientes'] = ConsultaAsistente.objects.filter(cliente_id=request.user.cliente_id, usuario=request.user)[:5]
    return render(request, 'asistente/asistente.html', ctx)
