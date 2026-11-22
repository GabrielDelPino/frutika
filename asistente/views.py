from django.shortcuts import render
from core.rls import con_cliente


@con_cliente('asistente')
def asistente(request):
    return render(request, 'asistente/asistente.html', {'pendiente': True})
