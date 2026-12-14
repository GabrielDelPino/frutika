"""Sirve la aplicación de terreno (/app/) y la prueba de almacenamiento (/prueba/) desde la carpeta pwa/.
Se sirven desde Django y no como estáticos para que el service worker tenga alcance sobre /app/."""
import mimetypes
from pathlib import Path
from django.conf import settings
from django.http import FileResponse, Http404
from django.views.decorators.cache import never_cache

RAIZ = Path(settings.BASE_DIR) / 'pwa'
# Tipos explícitos para ONNX Runtime Web (spec 005): el navegador compila WebAssembly en streaming solo con application/wasm,
# y los módulos .mjs deben ser JavaScript en cualquier sistema (mimetypes depende del sistema operativo).
TIPOS = {'.wasm': 'application/wasm', '.mjs': 'text/javascript', '.js': 'text/javascript', '.onnx': 'application/octet-stream'}


@never_cache
def servir(request, carpeta, ruta=''):
    base = (RAIZ / carpeta).resolve()
    archivo = (base / (ruta or 'index.html')).resolve()
    if base not in archivo.parents or not archivo.is_file():
        raise Http404()
    tipo = TIPOS.get(archivo.suffix) or mimetypes.guess_type(str(archivo))[0] or 'application/octet-stream'
    if archivo.suffix == '.webmanifest' or archivo.name == 'manifest.json':
        tipo = 'application/manifest+json'
    r = FileResponse(open(archivo, 'rb'), content_type=tipo)
    if archivo.name == 'sw.js':
        r['Service-Worker-Allowed'] = f'/{carpeta}/'
    return r
