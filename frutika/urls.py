from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path, re_path
from . import pwa

urlpatterns = [
    path('', lambda r: redirect('/panel/')),
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
    path('panel/', include('panel.urls')),
    path('panel/asistente/', include('asistente.urls')),
    re_path(r'^(?P<carpeta>app|prueba)/(?P<ruta>.*)$', pwa.servir),
    path('app', lambda r: redirect('/app/')),
    path('prueba', lambda r: redirect('/prueba/')),
]
