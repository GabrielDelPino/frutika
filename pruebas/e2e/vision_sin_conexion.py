"""Spec 005 de punta a punta en Chromium: sugerencia de madurez sin red, foto cambiada, usar y corregir, guardar,
sincronizar al volver la red, ver sugerido frente a confirmado en el panel y falla controlada si el modelo no carga.
Uso: python pruebas/e2e/vision_sin_conexion.py http://localhost:8000"""
import json, os, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000'
EV = Path(__file__).resolve().parents[1] / 'evidencias'; EV.mkdir(exist_ok=True)
FOTO = Path(__file__).resolve().parents[1] / 'js' / 'fixtures' / 'foto_bandeja.jpg'
log = []
def paso(t, **d):
    log.append({'t': time.strftime('%H:%M:%S'), 'paso': t, **d}); print(t, d or '')

LOTE = 'V' + time.strftime('%H%M%S')
with sync_playwright() as p:
    nav = p.chromium.launch()
    ctx = nav.new_context(viewport={'width': 820, 'height': 1180}, device_scale_factor=1)
    pg = ctx.new_page()
    errores = []
    pg.on('pageerror', lambda e: errores.append(str(e)))
    fallidas = []
    pg.on('requestfailed', lambda r: fallidas.append(r.url))
    pg.goto(BASE + '/app/')
    pg.fill('[name=usuario]', 'operario1'); pg.fill('[name=clave]', 'frutika2026'); pg.click('#fIngreso button')
    pg.wait_for_selector('#vInicio.activa')
    if not pg.evaluate('!!navigator.serviceWorker.controller'):
        pg.reload(); pg.wait_for_selector('#vInicio.activa')
    pg.wait_for_function("""caches.open('frutika-app-v20').then(c => c.match('/app/modelo/frutika-det-v1.onnx')).then(r => !!r)""", timeout=60000)
    paso('App instalada con red: modelo y ONNX Runtime guardados en el dispositivo (RF-005-09)')

    ctx.set_offline(True); fallidas.clear(); paso('Red desactivada')
    pg.click('#btnNueva'); pg.wait_for_selector('#vForm.activa')
    pg.fill('[name=lote_codigo]', LOTE); pg.select_option('[name=variedad_id]', label='Duke')
    pg.select_option('[name=mercado_id]', index=2)
    for k, v in {'temperatura_c': '12', 'brix': '12', 'firmeza': '72', 'peso_fruto_g': '2.3', 'calibre_mm': '15', 'bloom_pct': '80'}.items():
        pg.fill(f'[name={k}]', v)
    assert pg.is_hidden('#vision'), 'sin foto no se ofrece la sugerencia'
    pg.set_input_files('[name=foto]', str(FOTO)); pg.wait_for_selector('#vision', state='visible')
    pg.click('#btnSugerir'); pg.wait_for_selector('#visionRes', state='visible', timeout=60000)
    estado = pg.inner_text('#visionEstado'); conteo = pg.inner_text('#visionConteo')
    ms = int(re.search(r'modelo (\d+) ms', estado).group(1))
    paso('Sugerencia sin red (RF-005-01)', estado=estado, conteo=conteo.replace('\n', ' · '))
    assert 'Listo en' in estado and 'Revisar' in conteo and not fallidas, fallidas
    pg.screenshot(path=str(EV / 'e2e_vision_01_sugerencia_sin_red.png'), full_page=True)
    pg.locator('.vision').screenshot(path=str(EV / 'e2e_vision_01b_detalle.png'))
    AXE = Path(os.environ.get('AXE', '/opt/axe/node_modules/axe-core/axe.min.js'))
    if AXE.exists():   # WCAG 2.2 AA con la sugerencia en pantalla (mismas etiquetas que pruebas/e2e/accesibilidad.py)
        pg.add_script_tag(content=AXE.read_text())
        v = pg.evaluate('() => axe.run(document, {runOnly: {type: "tag", values: ["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]}}).then(r => r.violations.map(x => x.id + ":" + x.nodes.length))')
        paso('axe-core WCAG 2.2 AA con la sugerencia visible', violaciones=v)
        assert not v, v

    # RF-005-11: cambiar la foto descarta la sugerencia
    pg.set_input_files('[name=foto]', {'name': 'otra_foto.jpg', 'mimeType': 'image/jpeg', 'buffer': FOTO.read_bytes()})
    pg.wait_for_function("document.querySelector('#visionRes').hidden", timeout=5000)
    assert pg.is_hidden('#visionRes'); paso('Foto cambiada: la sugerencia anterior se descarta (RF-005-11)')
    pg.click('#btnSugerir'); pg.wait_for_selector('#visionRes', state='visible', timeout=60000)

    # RF-005-12: ignorar o cambiar la foto después de usar la sugerencia devuelve C01 y C02 a lo que tenían antes
    c01 = pg.locator('#defCalidad label', has_text='C01').locator('input'); c02 = pg.locator('#defCalidad label', has_text='C02').locator('input')
    c01.fill('7'); c02.fill('3')
    pg.click('#btnUsarSug')
    assert c01.input_value() != '7' and c02.input_value() != '3'
    pg.click('#btnIgnorarSug')
    assert c01.input_value() == '7' and c02.input_value() == '3', (c01.input_value(), c02.input_value())
    assert 'restauraron' in pg.inner_text('#visionEstado')
    paso('Ignorar tras usar: C01 y C02 vuelven a sus valores anteriores (RF-005-12)')
    pg.click('#btnUsarSug')
    assert c01.input_value() != '7'
    pg.set_input_files('[name=foto]', {'name': 'tercera_foto.jpg', 'mimeType': 'image/jpeg', 'buffer': FOTO.read_bytes()})
    pg.wait_for_function("document.querySelector('#visionRes').hidden", timeout=5000)
    assert c01.input_value() == '7' and c02.input_value() == '3', (c01.input_value(), c02.input_value())
    assert 'Se quitaron' in pg.inner_text('#visionEstado')
    paso('Cambiar la foto tras usar: no quedan valores de la foto anterior (RF-005-12)')
    pg.click('#btnSugerir'); pg.wait_for_selector('#visionRes', state='visible', timeout=60000)

    # RF-005-04: usar la sugerencia rellena C01 y C02, y siguen editables; se corrige C02
    gramos = pg.inner_text('#visionGramos')
    rojos, verdes = [float(x.replace(',', '.')) for x in re.findall(r'(\d+(?:[.,]\d+)?) g', gramos.replace('.', ''))[1:3]]
    pg.click('#btnUsarSug')
    assert abs(float(c01.input_value()) - rojos) < 0.05 and abs(float(c02.input_value()) - verdes) < 0.05
    c02.fill(str(round(verdes + 5, 1)))
    paso('Usar sugerencia rellena C01 y C02; se corrige C02 (RF-005-04)', rojos=rojos, verdes=verdes)
    pg.screenshot(path=str(EV / 'e2e_vision_02_valores_cargados.png'), full_page=True)
    pg.click('#btnGuardar'); pg.wait_for_selector('#vInicio.activa')
    reg = pg.evaluate(f"window.frutika.db.inspecciones().then(l => l.find(i => i.lote.codigo === '{LOTE}'))")
    s = reg['sugerencia_vision']
    assert s['decision'] == 'corregida' and s['version_modelo'] == 'frutika-det-v1' and s['umbral'] == 0.725
    assert abs(s['c02_final_g'] - (verdes + 5)) < 0.05 and abs(s['c01_final_g'] - rojos) < 0.05
    paso('Guardado sin red con decisión «corregida» (RF-005-05)', sugerencia=s)

    ctx.set_offline(False); paso('Red activada')
    pg.wait_for_function(f"window.frutika.db.inspecciones().then(l => l.find(i => i.lote.codigo === '{LOTE}')?.estado === 'sincronizado')", timeout=30000)
    paso('Sincronizado (RF-005-07)')
    pan = ctx.new_page()
    pan.goto(BASE + '/panel/ingresar/'); pan.fill('[name=username]', 'supervisor'); pan.fill('[name=password]', 'frutika2026')
    pan.click('button'); pan.goto(BASE + f'/panel/inspecciones/?lote={LOTE}'); pan.click('table a')
    html = pan.inner_text('main')
    assert 'Sugerencia de madurez' in html and 'Corregida' in html and 'frutika-det-v1' in html
    pan.screenshot(path=str(EV / 'e2e_vision_03_panel.png'), full_page=True)
    paso('Panel: sugerido frente a confirmado (RF-005-10)')

    # RF-005-08: si el modelo no está en el dispositivo y no hay red, se avisa y el registro manual sigue
    pg.evaluate("caches.open('frutika-app-v20').then(c => c.delete('/app/modelo/frutika-det-v1.onnx'))")
    ctx.set_offline(True); pg.reload(); pg.wait_for_selector('#vInicio.activa')
    pg.click('#btnNueva'); pg.wait_for_selector('#vForm.activa')
    pg.set_input_files('[name=foto]', str(FOTO)); pg.click('#btnSugerir')
    pg.wait_for_function("document.querySelector('#visionEstado').innerText.includes('No se pudo')", timeout=60000)
    assert pg.is_hidden('#visionRes') and pg.is_enabled('#btnGuardar')
    pg.locator('.vision').screenshot(path=str(EV / 'e2e_vision_04_modelo_no_disponible.png'))
    paso('Modelo no disponible: aviso y registro manual (RF-005-08)')
    assert not errores, errores
    nav.close()
(EV / 'e2e_vision_log.json').write_text(json.dumps(log, ensure_ascii=False, indent=1))
print('OK')
