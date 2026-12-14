"""Motor del asistente (spec 004). Responde solo con la base cargada: sin modelo generativo ni internet (D-003).

Flujo: valida la pregunta -> rechaza lo fuera de alcance (RF-004-07) -> datos del packing (RF-004-05) ->
requisitos del SAG por país y tema (RF-004-01), con respaldo de similitud TF-IDF y umbral de abstención
(RF-004-02). Cada respuesta del SAG lleva fuente, fecha, enlace, aviso de antigüedad y aviso legal
(RF-004-03, 04, 11). Cada consulta queda registrada (RF-004-09).
"""
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, timedelta
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from core.rls import fijar_cliente
from . import datos_packing
from .models import ConsultaAsistente, RequisitoSAG
from .resumen import AVISO_LEGAL

BUSCADOR_SAG = 'https://www2.sag.gob.cl/reqmercado/'
MAX_PREGUNTA = 500
UMBRAL_SIMILITUD = 0.20          # bajo este valor el asistente se abstiene
DIAS_ANTIGUEDAD = 365            # RF-004-04
ALCANCE = ('Puedo responder requisitos del SAG para arándano fresco de Estados Unidos, China y Corea del Sur '
           '(inspección, muestreo, etiquetado, declaración adicional, tratamiento, plagas, mosca de la fruta, '
           'registro y transporte) y tres consultas de su packing: lotes objetados hoy, defecto más frecuente '
           'de la semana y resultado de un lote.')

# País canónico (como en la base) -> alias normalizados (sin tildes, minúsculas).
PAISES = {
    'Estados Unidos': ['estados unidos', 'eeuu', 'ee uu', 'ee.uu', 'usa', 'usda', 'aphis', 'puerto rico', 'norteamerica'],
    'China': ['china'],
    'Corea del Sur': ['corea', 'korea'],
}
# Países sin ficha: el asistente lo dice en lugar de inventar (RF-004-02).
SIN_FICHA = ['europa', 'union europea', 'espana', 'alemania', 'holanda', 'paises bajos', 'reino unido', 'inglaterra',
             'japon', 'taiwan', 'india', 'tailandia', 'vietnam', 'mexico', 'canada', 'brasil', 'peru', 'argentina',
             'colombia', 'paraguay', 'ecuador', 'emiratos', 'arabia', 'israel', 'rusia', 'australia', 'nueva zelanda']
PALABRAS_PAIS = {w for alias in PAISES.values() for a in alias for w in a.split()} | {'sur', 'del'}
# Tema -> palabras clave normalizadas (se buscan como prefijo de palabra).
TEMAS_CLAVES = {
    'etiquetado': ['etiqueta', 'etiquet', 'rotul', 'envase', 'for korea', 'marcas distintivas'],
    'muestreo': ['muestreo', 'muestre', 'cuantas cajas', 'cuantas unidades'],
    'plagas': ['plaga', 'cuarentenari'],
    'mosca_fruta': ['mosca', 'ceratitis', 'medfly', 'brote'],
    'tratamiento': ['tratamiento', 'fumig', 'bromuro', 'frio', 'cold'],
    'declaracion_adicional': ['declaracion', 'declarar', 'frase', 'leyenda', 'que dice el certificado'],
    'region_huerto': ['region', 'maule', 'ohiggins', 'nuble', 'biobio', 'systems approach'],
    'registro': ['registro', 'inscri', 'listado', 'huerto aprobado', 'empacadora', 'virus'],
    'transporte': ['transporte', 'contenedor', 'sello', 'pallet', 'puerto', 'aereo', 'maritim', 'embarque', 'bodega', 'avion', 'barco', 'nave'],
    'inspeccion': ['inspeccion', 'condicion de ingreso', 'inspeccionar'],
}
GENERICAS = ['exige', 'requisito', 'requiere', 'necesito', 'piden', 'pide', 'normativa', 'sag', 'que hay que']
PARADA = {'de', 'la', 'el', 'los', 'las', 'un', 'una', 'y', 'o', 'a', 'en', 'que', 'para', 'por', 'con', 'se', 'es',
          'al', 'del', 'lo', 'su', 'sus', 'como', 'cual', 'cuales', 'debe', 'deben', 'hay', 'si', 'no', 'me', 'mi'}
# Acciones fuera de alcance: decidir, emitir, modificar (RF-004-07).
RECHAZO = [r'\bapru[eo]b', r'\baprobar', r'\brecha[zc]', r'\bobjet(a|ar|e)\b', r'\bemit', r'\bgenera(r|me)?\b.*certificad',
           r'\bcertifica(r|me)\b', r'\b(borra|elimina|cambia|modifica|corrige|edita)(r)?\b', r'\bdebo\b.*\b(enviar|exportar|despachar)',
           r'\bpuedo\b.*\b(enviar|exportar|despachar)', r'\bdeberia\b.*\b(enviar|exportar|aprobar)']


def normalizar(texto):
    t = unicodedata.normalize('NFKD', texto.lower())
    t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 .]', ' ', t)).strip()


def _contiene(t, clave):
    return re.search(r'(?<![a-z0-9])' + re.escape(clave), t) is not None


@dataclass
class Respuesta:
    tipo: str                        # 'sag' | 'datos' | 'rechazo'
    respondio: bool
    mensaje: str
    bloques: list = field(default_factory=list)   # filas del SAG con fuente, fecha, enlace, texto original
    avisos: list = field(default_factory=list)
    enlace_buscador: str = ''
    requisitos_ids: list = field(default_factory=list)
    datos: dict = field(default_factory=dict)


def _abstencion(motivo):
    return Respuesta('sag', False, f'No encontré información. {motivo}', avisos=[AVISO_LEGAL],
                     enlace_buscador=BUSCADOR_SAG)


def _paises_en(t):
    return [p for p, alias in PAISES.items() if any(_contiene(t, a) for a in alias)]


def _temas_en(t):
    return [tema for tema, claves in TEMAS_CLAVES.items() if any(_contiene(t, c) for c in claves)][:3]


def _similares(t, filas):
    """Respaldo por similitud TF-IDF sobre título y palabras clave. Devuelve la mejor fila sobre el umbral."""
    docs = [normalizar(f"{f.titulo.split(': ', 1)[-1]} {f.palabras_clave}") for f in filas]
    consulta = ' '.join(w for w in t.split() if w not in PARADA and w not in PALABRAS_PAIS)
    if not docs or not consulta:
        return []
    vec = TfidfVectorizer(stop_words=list(PARADA), sublinear_tf=True)
    try:
        m = vec.fit_transform(docs)
    except ValueError:
        return []
    puntajes = linear_kernel(vec.transform([consulta]), m).ravel()
    mejor = puntajes.argmax()
    return [filas[mejor]] if puntajes[mejor] >= UMBRAL_SIMILITUD else []


def _bloque(f, hoy):
    antigua = (hoy - f.fecha_consulta) > timedelta(days=DIAS_ANTIGUEDAD)
    return {'id': str(f.id), 'titulo': f.titulo, 'texto': f.texto, 'fuente': f.fuente, 'enlace': f.enlace,
            'fecha_consulta': f.fecha_consulta.isoformat(), 'desactualizada': antigua}


def responder_sag(pregunta, hoy=None):
    hoy = hoy or date.today()
    t = normalizar(pregunta)
    if any(_contiene(t, p) for p in SIN_FICHA):
        return _abstencion('No tengo la ficha de ese país o mercado. Consulte el buscador de Requisitos por País del SAG.')
    paises = _paises_en(t)
    if not paises:
        return _abstencion('Indique el país de destino (Estados Unidos, China o Corea del Sur) o consulte el buscador del SAG.')
    condicion = 'congelado' if re.search(r'congelad|\biqf\b', t) else 'fresco'
    base = RequisitoSAG.objects.filter(pais__in=paises, condicion=condicion)
    temas = _temas_en(t)
    if temas:
        filas = list(base.filter(tema__in=temas))
    else:
        filas = []
        for pais in paises:
            filas += _similares(t, list(base.filter(pais=pais)))
        if not filas and any(_contiene(t, g) for g in GENERICAS):
            filas = list(base.filter(tema='inspeccion'))
    if not filas:
        return _abstencion('No tengo una ficha cargada sobre ese tema. Consulte el buscador de Requisitos por País del SAG.')
    avisos = [AVISO_LEGAL]
    bloques = [_bloque(f, hoy) for f in filas]
    if any(b['desactualizada'] for b in bloques):
        avisos.insert(0, 'Algún documento fuente tiene más de un año desde su fecha de consulta y puede estar desactualizado.')
    if condicion == 'congelado':
        avisos.append('Frutika trata fruta fresca; el dato de congelado es de apoyo.')
    nombres = ', '.join(dict.fromkeys(b['titulo'] for b in bloques))
    return Respuesta('sag', True, f'Según Requisitos por País del SAG: {nombres}.', bloques=bloques, avisos=avisos,
                     enlace_buscador=BUSCADOR_SAG, requisitos_ids=[b['id'] for b in bloques])


def _responder_datos(t, cliente_id, ahora=None):
    """Devuelve Respuesta si la pregunta es una de las tres consultas del packing; None si no."""
    if 'objet' in t and ('hoy' in t or 'lote' in t):
        d = datos_packing.lotes_objetados_hoy(cliente_id, ahora)
        if d['cantidad']:
            n = d['cantidad']
            msg = (f"Hoy hay {n} lote objetado: " if n == 1 else f"Hoy hay {n} lotes objetados: ") + ', '.join(d['lotes']) + '.'
        else:
            msg = 'Hoy no hay lotes objetados.'
        return Respuesta('datos', True, msg, datos=d)
    if 'defecto' in t and re.search(r'frecuen|comun|mas (se )?repite|mas aparece', t):
        d = datos_packing.defecto_mas_frecuente_semana(cliente_id, ahora)
        if d['defecto']:
            msg = (f"En los últimos 7 días el defecto más frecuente es {d['defecto']} ({d['codigo']}): aparece en "
                   f"{d['inspecciones_con_defecto']} de {d['inspecciones_semana']} inspecciones.")
        else:
            msg = 'En los últimos 7 días no hay defectos registrados.'
        return Respuesta('datos', True, msg, datos=d)
    m = re.search(r'\blotes?\s+([a-z]*\d[a-z0-9\-_.]*)', t)     # un código de lote lleva al menos un dígito
    if m and re.search(r'\b(resultado|estado|salio|quedo|ultima inspeccion)\b', t):
        d = datos_packing.resultado_lote(cliente_id, m.group(1))
        if d is None:
            return Respuesta('datos', False, f'No encontré el lote {m.group(1).upper()} en su packing.')
        if d['resultado'] is None:
            return Respuesta('datos', True, f"El lote {d['lote']} no tiene inspecciones registradas.", datos=d)
        return Respuesta('datos', True, f"Lote {d['lote']}: última inspección {d['resultado']} "
                         f"({d['inspecciones']} {'inspección registrada' if d['inspecciones'] == 1 else 'inspecciones registradas'}). Es un dato registrado, no una decisión de Frutika.", datos=d)
    return None


def _rechazo(t):
    return any(re.search(p, t) for p in RECHAZO)


def responder(pregunta, cliente_id, hoy=None, ahora=None):
    """Clasifica y responde. No registra ni toca permisos: eso lo hace consultar()."""
    pregunta = (pregunta or '').strip()
    if not pregunta:
        return Respuesta('rechazo', False, f'Escriba una pregunta. {ALCANCE}')
    if len(pregunta) > MAX_PREGUNTA:
        return Respuesta('rechazo', False, f'La pregunta supera los {MAX_PREGUNTA} caracteres. {ALCANCE}')
    t = normalizar(pregunta)
    if _rechazo(t):
        return Respuesta('rechazo', False, f'No puedo decidir aprobaciones, emitir certificados ni modificar datos: '
                         f'eso lo hacen las personas y el SAG. {ALCANCE}')
    r = _responder_datos(t, cliente_id, ahora)
    return r or responder_sag(pregunta, hoy)


def consultar(usuario, pregunta, hoy=None, ahora=None):
    """Punto de entrada para la pantalla: valida permiso y cliente, responde y registra la consulta."""
    if not usuario.is_authenticated or not usuario.cliente_id or not usuario.puede('asistente'):
        raise PermissionError('Sin permiso para consultar el asistente')
    fijar_cliente(usuario.cliente_id)
    r = responder(pregunta, usuario.cliente_id, hoy, ahora)
    ConsultaAsistente.objects.create(cliente_id=usuario.cliente_id, usuario=usuario, pregunta=(pregunta or '')[:MAX_PREGUNTA],
                                     tipo=r.tipo, respondio=r.respondio, requisitos=r.requisitos_ids)
    return r
