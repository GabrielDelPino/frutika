"""Pantalla de rangos del jefe de calidad: validaciones del formulario y mensajes claros."""
import pytest
from calidad.models import RangoCalidad
from core.rls import fijar_cliente

URL = '/panel/rangos/'


def guardar(client, a, **campos):
    client.force_login(a['usuarios']['administrador'])
    return client.post(f"{URL}?variedad={a['variedad'].id}", {k: str(v) for k, v in campos.items()}, follow=True)


@pytest.mark.django_db
def test_minimo_mayor_que_maximo_no_guarda_y_explica(dos_clientes, client):
    a, _ = dos_clientes
    r = guardar(client, a, brix_min='15', brix_max='10')
    t = r.content.decode()
    assert 'No se guardó' in t and 'Sólidos solubles (°Brix): el mínimo (15) no puede ser mayor que el máximo (10)' in t
    fijar_cliente(a['cliente'].id)
    assert not RangoCalidad.objects.filter(parametro='brix', minimo=15).exists()


@pytest.mark.django_db
def test_acepta_coma_decimal_y_vacio_es_sin_limite(dos_clientes, client):
    a, _ = dos_clientes
    r = guardar(client, a, brix_min='10,5', brix_max='')
    assert 'guardados' in r.content.decode()
    fijar_cliente(a['cliente'].id)
    rg = RangoCalidad.objects.get(variedad=a['variedad'], parametro='brix')
    assert float(rg.minimo) == 10.5 and rg.maximo is None


@pytest.mark.django_db
def test_texto_que_no_es_numero_se_rechaza_con_mensaje_legible(dos_clientes, client):
    a, _ = dos_clientes
    t = guardar(client, a, brix_min='abc').content.decode()
    assert 'No se guardó' in t and '«abc» no es un número' in t
    assert 'Sin límite' in t   # los campos vacíos lo indican
