"""Recepción de lotes de punta a punta: el recepcionista registra sin red, sincroniza, y el operario elige ese lote
al inspeccionar. Uso: python pruebas/e2e/recepcion.py http://127.0.0.1:8000"""
import sys, time, uuid
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000'
EV = Path(__file__).resolve().parents[1] / 'evidencias'
EV.mkdir(exist_ok=True)
LOTE = 'R' + uuid.uuid4().hex[:5].upper()


def ingresar(pg, usuario, vista):
    pg.goto(BASE + '/app/')
    pg.fill('[name=usuario]', usuario); pg.fill('[name=clave]', 'frutika2026'); pg.click('#fIngreso button')
    pg.wait_for_selector(vista + '.activa')


with sync_playwright() as p:
    nav = p.chromium.launch()
    ctx = nav.new_context(viewport={'width': 800, 'height': 1100})
    pg = ctx.new_page(); pg.on('pageerror', lambda e: print('ERROR JS', e))
    ingresar(pg, 'recepcion', '#vRecepcion')
    assert 'Recepción de lote' in pg.inner_text('#vRecepcion'); print('1. El recepcionista ve su pantalla, no la de inspección')
    assert not pg.is_visible('#vInicio')
    pg.wait_for_function('navigator.serviceWorker && navigator.serviceWorker.controller !== null', timeout=10000) if pg.evaluate('!!navigator.serviceWorker.controller') else pg.reload()
    pg.wait_for_selector('#vRecepcion.activa')
    ctx.set_offline(True)
    f = '#fRecep '
    pg.fill(f + '[name=r_codigo]', LOTE); pg.select_option(f + '[name=r_variedad_id]', label='Legacy')
    pg.fill(f + '[name=r_productor]', 'Fundo Los Aromos'); pg.fill(f + '[name=r_csg]', '81234'); pg.fill(f + '[name=r_guia_despacho]', '5521')
    pg.fill(f + '[name=r_cuartel]', 'C-4'); pg.fill(f + '[name=r_peso_kg]', '1250.5'); pg.fill(f + '[name=r_bins]', '52')
    pg.screenshot(path=str(EV / 'recepcion_01_formulario.png'), full_page=True)
    pg.click('#btnGuardarRecep'); pg.wait_for_function("(c) => document.querySelector('#listaRecep').innerText.includes(c)", arg=LOTE, timeout=15000)
    assert LOTE in pg.inner_text('#listaRecep') and 'pendiente' in pg.inner_text('#listaRecep'); print('2. Guardada sin red, queda pendiente')
    pg.reload(); pg.wait_for_selector('#vRecepcion.activa')
    assert LOTE in pg.inner_text('#listaRecep'); print('3. Tras recargar sin red sigue guardada')
    ctx.set_offline(False)
    pg.wait_for_function("document.querySelector('#listaRecep').innerText.includes('sincronizado')", timeout=20000)
    pg.screenshot(path=str(EV / 'recepcion_02_sincronizada.png'), full_page=True); print('4. Sincronizada al volver la red')

    op = nav.new_context(viewport={'width': 800, 'height': 1100}).new_page(); op.on('pageerror', lambda e: print('ERROR JS', e))
    ingresar(op, 'operario1', '#vInicio')
    op.click('#btnNueva'); op.wait_for_selector('#vForm.activa')
    assert op.is_visible('#lblRecibido'); op.select_option('[name=lote_recibido]', value=LOTE)
    assert op.input_value('#fInsp [name=productor]') == 'Fundo Los Aromos' and op.input_value('#fInsp [name=guia_despacho]') == '5521'
    assert '1250.50 kg' in op.inner_text('#infoRecibido') and '52 bins' in op.inner_text('#infoRecibido')
    assert all(op.is_disabled(f'#fInsp [name={n}]') for n in ['lote_codigo', 'variedad_id', 'productor', 'csg', 'guia_despacho']); print('   Los datos del lote quedan bloqueados')
    op.screenshot(path=str(EV / 'recepcion_03_operario_elige_lote.png'), full_page=True); print('5. El operario elige el lote y se completan los datos')
    op.select_option('[name=lote_recibido]', value=''); assert not op.is_disabled('#fInsp [name=productor]'); print('   Con «Otro lote» vuelven a ser editables')
    op.select_option('[name=lote_recibido]', value=LOTE)
    op.select_option('[name=mercado_id]', index=2)
    for k, v in {'temperatura_c': '8', 'brix': '12', 'firmeza': '72', 'peso_fruto_g': '2.3', 'calibre_mm': '15', 'bloom_pct': '80'}.items():
        op.fill(f'[name={k}]', v)
    op.click('#btnGuardar'); op.wait_for_selector('#vInicio.activa')
    op.wait_for_function("document.querySelector('#lista').innerText.includes('sincronizado')", timeout=20000); print('6. Inspección del lote recibido sincronizada')

    pan = nav.new_context().new_page()
    pan.goto(BASE + '/panel/ingresar/'); pan.fill('[name=username]', 'supervisor'); pan.fill('[name=password]', 'frutika2026'); pan.click('button')
    pan.goto(BASE + f'/panel/trazabilidad/?lote={LOTE}')
    t = pan.inner_text('main')
    assert '1250' in t and 'C-4' in t and '52 bins' in t and 'Recepcionista Uno' in t; print('7. El panel muestra la recepción en la trazabilidad')
    pan.screenshot(path=str(EV / 'recepcion_04_panel_trazabilidad.png'), full_page=True)
    nav.close()
print('OK')
