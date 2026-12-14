"""PR-27 (WCAG 2.2 AA): revisión automática de accesibilidad de la app de terreno y del panel con axe-core.

axe-core revisa las reglas automatizables de WCAG 2.0, 2.1 y 2.2 en los niveles A y AA (contraste, nombres de los
controles, etiquetas, idioma, estructura, tamaño de los objetivos táctiles). No reemplaza una revisión manual con
teclado y lector de pantalla, que queda en el plan (paquete 8.1).

Uso: AXE=/ruta/axe.min.js python pruebas/e2e/accesibilidad.py http://127.0.0.1:8000
(axe-core se instala con: npm install axe-core@4.10.3)
"""
import json, os, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000'
AXE = Path(os.environ.get('AXE', '/opt/axe/node_modules/axe-core/axe.min.js')).read_text()
EV = Path(__file__).resolve().parents[1] / 'evidencias'
ETIQUETAS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']


def revisar(pg, nombre, res):
    pg.add_script_tag(content=AXE)
    r = pg.evaluate('(t) => axe.run(document, {runOnly: {type: "tag", values: t}})', ETIQUETAS)
    res[nombre] = {'reglas_aprobadas': len(r['passes']), 'incompletas_revisar_a_mano': len(r['incomplete']),
                   'violaciones': [{'regla': v['id'], 'impacto': v['impact'], 'elementos': len(v['nodes']),
                                    'descripcion': v['help'], 'ejemplo': v['nodes'][0]['target'][0] if v['nodes'] else ''}
                                   for v in r['violations']]}


res = {}
with sync_playwright() as p:
    nav = p.chromium.launch()
    app = nav.new_context(viewport={'width': 800, 'height': 1280}).new_page()   # tablet de 10 pulgadas
    app.goto(BASE + '/app/'); app.wait_for_selector('#vIngreso.activa'); revisar(app, 'App: ingreso', res)
    app.fill('[name=usuario]', 'operario1'); app.fill('[name=clave]', 'frutika2026'); app.click('#fIngreso button')
    app.wait_for_selector('#vInicio.activa'); revisar(app, 'App: inicio y lista', res)
    app.click('#btnNueva'); app.wait_for_selector('#vForm.activa'); revisar(app, 'App: formulario de inspección', res)
    rec = nav.new_context(viewport={'width': 800, 'height': 1280}).new_page()   # recepcionista
    rec.goto(BASE + '/app/'); rec.wait_for_selector('#vIngreso.activa')
    rec.fill('[name=usuario]', 'recepcion'); rec.fill('[name=clave]', 'frutika2026'); rec.click('#fIngreso button')
    rec.wait_for_selector('#vRecepcion.activa'); revisar(rec, 'App: recepción de lotes', res)
    pan = nav.new_context(viewport={'width': 1366, 'height': 900}).new_page()
    pan.goto(BASE + '/panel/ingresar/'); revisar(pan, 'Panel: ingreso', res)
    pan.fill('[name=username]', 'supervisor'); pan.fill('[name=password]', 'frutika2026'); pan.click('button'); pan.wait_for_url('**/panel/')
    for nombre, ruta in [('Panel: inicio', '/panel/'), ('Panel: inspecciones', '/panel/inspecciones/'), ('Panel: lotes', '/panel/lotes/'),
                         ('Panel: alertas', '/panel/alertas/'), ('Panel: trazabilidad', '/panel/trazabilidad/?lote=V00042'),
                         ('Panel: sin permiso (rangos con rol supervisor)', '/panel/rangos/')]:
        pan.goto(BASE + ruta); revisar(pan, nombre, res)
    pan.goto(BASE + '/panel/inspecciones/'); pan.click('table a'); revisar(pan, 'Panel: detalle', res)
    version = pan.evaluate('axe.version')
    adm = nav.new_context(viewport={'width': 1366, 'height': 900}).new_page()
    adm.goto(BASE + '/panel/ingresar/'); adm.fill('[name=username]', 'admin'); adm.fill('[name=password]', 'frutika2026')
    adm.click('button'); adm.wait_for_url('**/panel/'); revisar(adm, 'Panel: inicio del jefe de calidad', res)
    adm.goto(BASE + '/panel/rangos/'); revisar(adm, 'Panel: rangos (administrador)', res)
    ger = nav.new_context(viewport={'width': 1366, 'height': 900}).new_page()
    ger.goto(BASE + '/panel/ingresar/'); ger.fill('[name=username]', 'gerente'); ger.fill('[name=password]', 'frutika2026')
    ger.click('button'); ger.wait_for_url('**/panel/'); revisar(ger, 'Panel: inicio del gerente', res)
    ger.goto(BASE + '/panel/?productor=Los&desde=2026-01-01'); revisar(ger, 'Panel: inicio del gerente con filtros', res)
    nav.close()

salida = {'fecha': time.strftime('%Y-%m-%d %H:%M'), 'herramienta': f'axe-core {version}', 'etiquetas': ETIQUETAS, 'paginas': res,
          'total_violaciones': sum(len(v['violaciones']) for v in res.values())}
(EV / f'accesibilidad_{time.strftime("%Y-%m-%d_%H%M")}.json').write_text(json.dumps(salida, ensure_ascii=False, indent=1))
print(json.dumps(salida, ensure_ascii=False, indent=1))
