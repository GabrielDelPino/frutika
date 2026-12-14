from django.urls import path
from . import views
urlpatterns = [
    path('token/', views.Ingresar.as_view()),
    path('catalogo/', views.Catalogo.as_view()),
    path('recepciones/', views.Recepciones.as_view()),
    path('sync/', views.Sincronizar.as_view()),
    path('fotos/', views.SubirFoto.as_view()),
    path('conciliacion/', views.Conciliacion.as_view()),
]
