from django.contrib.auth import views as auth_views
from django.urls import path
from . import views
urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('ingresar/', views.Ingresar.as_view(), name='ingresar'),
    path('salir/', auth_views.LogoutView.as_view(next_page='/panel/ingresar/'), name='salir'),
    path('inspecciones/', views.inspecciones, name='inspecciones'),
    path('inspecciones/<uuid:pk>/', views.detalle, name='detalle'),
    path('inspecciones/<uuid:pk>/corregir/', views.corregir, name='corregir'),
    path('lotes/', views.lotes, name='lotes'),
    path('alertas/', views.alertas, name='alertas'),
    path('rangos/', views.rangos, name='rangos'),
    path('umbrales/', views.umbrales, name='umbrales'),
    path('usuarios/', views.usuarios, name='usuarios'),
    path('usuarios/nuevo/', views.usuario_nuevo, name='usuario_nuevo'),
    path('usuarios/<uuid:pk>/', views.usuario_editar, name='usuario_editar'),
    path('fotos/<uuid:pk>/', views.foto, name='foto'),
    path('trazabilidad/', views.trazabilidad, name='trazabilidad'),
]
