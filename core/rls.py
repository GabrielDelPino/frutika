"""Aislamiento entre clientes con seguridad a nivel de fila (RLS) de PostgreSQL.

Las políticas de la migración calidad.0002 comparan cliente_id con la variable de sesión
app.cliente_id. Esta se fija con set_config(..., true), que vale solo dentro de la transacción
de la petición (ATOMIC_REQUESTS). Si no se fija, las consultas no devuelven filas.
"""
from functools import wraps
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.shortcuts import render


def fijar_cliente(cliente_id):
    with connection.cursor() as c:
        c.execute("SELECT set_config('app.cliente_id', %s, true)", [str(cliente_id) if cliente_id else ''])


def con_cliente(accion):
    """Decorador para vistas del panel: exige sesión, permiso del rol y fija el cliente."""
    def deco(vista):
        @login_required
        @wraps(vista)
        def envuelta(request, *a, **kw):
            if not request.user.puede(accion):
                # Página con título e idioma (WCAG 2.2, PR-27) y el mismo código 403.
                return render(request, 'panel/sin_permiso.html', status=403)
            fijar_cliente(request.user.cliente_id)
            return vista(request, *a, **kw)
        return envuelta
    return deco
