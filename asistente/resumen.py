"""Resumen del SAG por destino para la tablet (RF-004-08). Módulo liviano: lo importa la API del catálogo."""
import re
from .models import RequisitoSAG

AVISO_LEGAL = ('Los requisitos pueden cambiar en cualquier momento: ratifíquelos con el SAG antes de exportar. '
               'Frutika no emite certificados ni reemplaza la inspección del SAG.')
TEMAS = [('inspeccion', 'Inspección'), ('region_huerto', 'Región del huerto'), ('etiquetado', 'Etiquetado y envase')]
EJEMPLOS_PLAGAS = 8


def _plagas(fila):
    """Cuenta y ejemplos de la lista de plagas de la ficha; sin lista cerrada devuelve el texto de la ficha."""
    m = re.search(r'\): (.*?)\. Revisada', fila.texto, re.S)
    if not m:
        return fila.texto
    nombres = [re.sub(r'\s*\(.*$', '', x).strip() for x in m.group(1).split('; ')]
    return (f'El SAG lista {len(nombres)} plagas cuarentenarias para {fila.pais}, entre ellas: '
            f'{", ".join(nombres[:EJEMPLOS_PLAGAS])}. La lista completa está en el asistente del panel.')


def resumen_destino(pais):
    """Dict con bloques de texto para el destino, o None si no hay ficha de arándano fresco para ese país."""
    if not pais or not pais.strip():
        return None
    filas = list(RequisitoSAG.objects.filter(pais__iexact=pais.strip(), condicion='fresco'))
    if not filas:
        return None
    por_tema = {f.tema: f for f in filas}
    usadas = [por_tema[t] for t, _ in TEMAS if t in por_tema]
    bloques = [{'titulo': titulo, 'texto': por_tema[t].texto} for t, titulo in TEMAS if t in por_tema]
    if 'plagas' in por_tema:
        usadas.append(por_tema['plagas'])
        bloques.append({'titulo': 'Plagas cuarentenarias', 'texto': _plagas(por_tema['plagas'])})
    if not bloques:
        return None
    return {'pais': filas[0].pais, 'bloques': bloques,
            'fuente': '; '.join(dict.fromkeys(f.fuente for f in usadas)),
            'enlace': usadas[0].enlace, 'fecha_consulta': min(f.fecha_consulta for f in usadas).isoformat(),
            'aviso': AVISO_LEGAL}
