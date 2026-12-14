"""RF-004-08: la app de terreno muestra el resumen del SAG del destino, sin conexión y sin cerrarse al llenar datos.
Uso: python pruebas/e2e/resumen_destino.py http://localhost:8000   (requiere datos de demostración y requisitos cargados:
python manage.py cargar_demo && python manage.py cargar_requisitos_sag)"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000'
EV = Path(__file__).resolve().parents[1] / 'evidencias'
EV.mkdir(exist_ok=True)

with sync_playwright() as p:
    nav = p.chromium.launch()
    ctx = nav.new_context(viewport={'width': 800, 'height': 1100})
    pg = ctx.new_page()
    errores = []
    pg.on('pageerror', lambda e: errores.append(str(e)))
    pg.goto(BASE + '/app/')
    pg.fill('[name=usuario]', 'operario1'); pg.fill('[name=clave]', 'frutika2026'); pg.click('#fIngreso button')
    pg.wait_for_selector('#vInicio.activa')
    if not pg.evaluate('!!navigator.serviceWorker.controller'):
        pg.evaluate('navigator.serviceWorker.ready.then(() => true)')   # no recargar mientras el service worker se instala
        pg.reload(); pg.wait_for_selector('#vInicio.activa')
    pg.wait_for_function('navigator.serviceWorker.controller !== null', timeout=10000)
    ctx.set_offline(True)                                   # a partir de aquí no hay red
    pg.click('#btnNueva'); pg.wait_for_selector('#vForm.activa')
    assert pg.is_hidden('#reqSag')                          # sin destino no hay resumen
    pg.select_option('[name=mercado_id]', label='China (inspección origen)')
    assert pg.is_visible('#reqSag details')
    pg.click('#reqSag summary')
    texto = pg.inner_text('#reqSag')
    for esperado in ['Requisitos del SAG para China', 'Inspección', 'Etiquetado y envase', "EXPORT TO THE PEOPLE'S REPUBLIC OF CHINA",
                     'El SAG lista 57 plagas cuarentenarias', 'Fuente:', '07-12-2026', 'ratifíquelos con el SAG']:
        assert esperado in texto, esperado
    pg.fill('[name=brix]', '12'); pg.fill('[name=temperatura_c]', '5')    # llenar datos no debe cerrar el desplegable
    assert pg.get_attribute('#reqSag details', 'open') is not None
    pg.screenshot(path=str(EV / 'e2e_05_resumen_sag_sin_red.png'), full_page=True)
    pg.select_option('[name=mercado_id]', label='Corea del Sur (inspección origen)')
    pg.click('#reqSag summary')                             # al cambiar de destino el resumen se dibuja cerrado
    assert 'FOR KOREA' in pg.inner_text('#reqSag') and 'China' not in pg.inner_text('#reqSag summary')
    pg.select_option('[name=mercado_id]', label='Europa (inspección origen)')
    assert pg.is_hidden('#reqSag')                          # sin ficha no se muestra nada ni se inventa
    assert not errores, errores
    nav.close()
print('OK')
