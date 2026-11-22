"""Recorrido de punta a punta: ingresar, registrar sin red, recargar sin red, volver la red, sincronizar
y ver el registro en el panel. Uso: python pruebas/e2e/flujo_sin_conexion.py http://localhost:8000"""
import sys, time, json
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8000'
EV = Path(__file__).resolve().parents[1] / 'evidencias'
EV.mkdir(exist_ok=True)
log = []
def paso(t):
    log.append({'t': time.strftime('%H:%M:%S'), 'paso': t}); print(t)

with sync_playwright() as p:
    nav = p.chromium.launch()
    ctx = nav.new_context(viewport={'width': 800, 'height': 1100})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: print('ERROR JS', e))
    pg.goto(BASE + '/app/')
    pg.fill('[name=usuario]', 'operario1'); pg.fill('[name=clave]', 'frutika2026'); pg.click('#fIngreso button')
    pg.wait_for_selector('#vInicio.activa'); paso('Ingreso y catálogo descargado')
    pg.wait_for_function('navigator.serviceWorker && navigator.serviceWorker.controller !== null', timeout=10000) if pg.evaluate('!!navigator.serviceWorker.controller') else pg.reload()
    pg.wait_for_selector('#vInicio.activa')
    ctx.set_offline(True); paso('Red desactivada')
    pg.click('#btnNueva'); pg.wait_for_selector('#vForm.activa')
    pg.fill('[name=lote_codigo]', 'L9001'); pg.select_option('[name=variedad_id]', label='Legacy')
    pg.fill('[name=productor]', 'Productor Prueba'); pg.fill('[name=csg]', '81234'); pg.fill('[name=guia_despacho]', '7788')
    pg.select_option('[name=mercado_id]', index=2)  # China
    for k, v in {'temperatura_c': '18.6', 'brix': '12', 'firmeza': '72', 'peso_fruto_g': '2.3', 'calibre_mm': '13', 'bloom_pct': '80'}.items():
        pg.fill(f'[name={k}]', v)
    defs = pg.query_selector_all('#defCalidad [data-defecto]')
    defs[0].fill('20'); defs[7].fill('40')
    pg.query_selector_all('#defCondicion [data-defecto]')[0].fill('30')
    pg.screenshot(path=str(EV / 'e2e_01_formulario_sin_red.png'), full_page=True); paso('Formulario completo sin red, con alertas locales')
    pg.click('#btnGuardar'); pg.wait_for_selector('#vInicio.activa')
    assert pg.inner_text('#lista').count('pendiente') >= 1
    pg.reload(); pg.wait_for_selector('#vInicio.activa'); paso('Recarga sin red: la app abre desde el service worker')
    assert 'L9001' in pg.inner_text('#lista')
    pg.screenshot(path=str(EV / 'e2e_02_pendiente_tras_recarga.png'), full_page=True)
    ctx.set_offline(False); paso('Red activada')
    pg.wait_for_function("document.querySelector('#lista').innerText.includes('sincronizado')", timeout=20000)
    pg.screenshot(path=str(EV / 'e2e_03_sincronizado.png'), full_page=True); paso('Registro sincronizado')
    pan = ctx.new_page()
    pan.goto(BASE + '/panel/ingresar/'); pan.fill('[name=username]', 'supervisor'); pan.fill('[name=password]', 'frutika2026')
    pan.click('button'); pan.goto(BASE + '/panel/inspecciones/?lote=L9001')
    assert 'L9001' in pan.inner_text('table'); pan.click('table a')
    pan.screenshot(path=str(EV / 'e2e_04_panel_detalle.png'), full_page=True); paso('Visible en el panel del supervisor')
    nav.close()
(EV / 'e2e_flujo_log.json').write_text(json.dumps(log, ensure_ascii=False, indent=1))
print('OK')
