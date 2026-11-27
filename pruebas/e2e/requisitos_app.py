"""PR-24 a PR-26: requisitos de la app de terreno que no tenían caso propio, con la app real en Chromium.

PR-24 (001-R1): al ingresar por primera vez con red, la tablet descarga variedades, rangos, mercados y defectos y
       los guarda; sin red, el formulario los ofrece.
PR-25 (001-R8): una foto de 4.000 × 3.000 píxeles adjunta en el formulario se reduce a 1.280 píxeles en su lado
       mayor y queda guardada junto con la inspección.
PR-26 (002-R8): si el operario edita un registro mientras se envía, la tablet no lo marca como sincronizado con la
       respuesta de ese envío (no lo cuenta entre los confirmados) y lo reenvía; el servidor termina con el valor editado.

Uso: python pruebas/e2e/requisitos_app.py http://127.0.0.1:8000
"""
import asyncio, io, json, sys, tempfile, time
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000'
EV = Path(__file__).resolve().parents[1] / 'evidencias'


async def llenar(pg, lote, brix='12'):
    await pg.click('#btnNueva'); await pg.wait_for_selector('#vForm.activa')
    await pg.fill('[name=lote_codigo]', lote); await pg.select_option('[name=variedad_id]', index=1)
    await pg.fill('[name=productor]', 'Productor requisitos'); await pg.fill('[name=csg]', '81234')
    await pg.select_option('[name=mercado_id]', index=1)
    for k, v in {'temperatura_c': '8', 'brix': brix, 'firmeza': '72', 'peso_fruto_g': '2.3', 'calibre_mm': '14', 'bloom_pct': '80'}.items():
        await pg.fill(f'[name={k}]', v)


async def main():
    log = {'fecha': time.strftime('%Y-%m-%d %H:%M'), 'base': BASE}
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        ctx = await nav.new_context(viewport={'width': 800, 'height': 1100}); pg = await ctx.new_page()
        errores_js = []; pg.on('pageerror', lambda e: errores_js.append(str(e)))
        await pg.goto(BASE + '/app/')
        await pg.fill('[name=usuario]', 'operario2'); await pg.fill('[name=clave]', 'frutika2026'); await pg.click('#fIngreso button')
        await pg.wait_for_selector('#vInicio.activa')
        await pg.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000)

        # ---- PR-24: catálogo descargado y usado sin red ----
        cat = await pg.evaluate("""async () => { const c = await window.frutika.db.leerConfig('catalogo');
            return {variedades: c.variedades.length, mercados: c.mercados.length, defectos: c.defectos.length,
                    variedades_con_rangos: Object.keys(c.rangos || {}).length}; }""")
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_selector('#vInicio.activa')
        await pg.click('#btnNueva'); await pg.wait_for_selector('#vForm.activa')
        opciones = await pg.evaluate("""() => ({variedades: document.querySelectorAll('[name=variedad_id] option').length - 1,
            mercados: document.querySelectorAll('[name=mercado_id] option').length - 1,
            defectos: document.querySelectorAll('[data-defecto]').length})""")
        await pg.click('#btnCancelar')
        log['PR-24_catalogo'] = {'guardado_en_la_tablet': cat, 'ofrecido_sin_red': opciones,
                                 'aprobado': min(cat.values()) > 0 and opciones['variedades'] == cat['variedades']
                                 and opciones['mercados'] == cat['mercados'] and opciones['defectos'] == cat['defectos']}

        # ---- PR-25: foto reducida a 1.280 px, guardada con la inspección ----
        img = Image.new('RGB', (4000, 3000))
        for x in range(0, 4000, 50):
            for y in range(0, 3000, 50):
                img.paste((x % 255, y % 255, 120), (x, y, x + 50, y + 50))
        tmp = Path(tempfile.mkdtemp()) / 'grande.jpg'; img.save(tmp, 'JPEG', quality=92)
        lote_f = 'RQ' + time.strftime('%H%M') + 'F'
        await llenar(pg, lote_f)
        await pg.set_input_files('[name=foto]', str(tmp))
        await pg.wait_for_function("!document.querySelector('#vistaFoto').hidden")
        await pg.click('#btnGuardar'); await pg.wait_for_selector('#vInicio.activa')
        foto = await pg.evaluate("""async (lote) => { const {db} = window.frutika;
            const i = (await db.inspecciones()).find(x => x.lote.codigo === lote);
            const f = (await db.fotosDe(i.id))[0]; const b = await createImageBitmap(f.blob);
            return {inspeccion: !!i, foto_de_la_inspeccion: f.inspeccion_id === i.id, ancho: b.width, alto: b.height, bytes: f.blob.size}; }""", lote_f)
        log['PR-25_foto'] = {'original': {'ancho': 4000, 'alto': 3000, 'bytes': tmp.stat().st_size}, 'guardada': foto,
                             'aprobado': foto['inspeccion'] and foto['foto_de_la_inspeccion'] and max(foto['ancho'], foto['alto']) == 1280}

        # ---- PR-26: edición durante el envío ----
        lote_e = 'RQ' + time.strftime('%H%M') + 'E'
        await llenar(pg, lote_e, brix='11'); await pg.click('#btnGuardar'); await pg.wait_for_selector('#vInicio.activa')
        id_e = await pg.evaluate("async (l) => (await window.frutika.db.inspecciones()).find(x => x.lote.codigo === l).id", lote_e)
        llamado, soltar, envios = asyncio.Event(), asyncio.Event(), []

        async def retener(route):
            cuerpo = json.loads(route.request.post_data)
            envios.append({k['id']: k['valores'].get('brix') for k in cuerpo['registros'] if k['id'] == id_e})
            if len(envios) == 1:
                resp = await route.fetch()           # el servidor ya guardó el envío...
                llamado.set(); await soltar.wait()   # ...pero la respuesta llega después de la edición
                await route.fulfill(response=resp)
            else:
                await route.continue_()
        await pg.route('**/api/sync/', retener)
        await ctx.set_offline(False)
        await asyncio.wait_for(llamado.wait(), 30)
        await pg.click(f'.item[data-id="{id_e}"]'); await pg.wait_for_selector('#vForm.activa')
        await pg.fill('[name=brix]', '14.5'); await pg.click('#btnGuardar'); await pg.wait_for_selector('#vInicio.activa')
        soltar.set()
        t0 = time.time()
        while time.time() - t0 < 40:
            fin = await pg.evaluate("async (id) => { const i = await window.frutika.db.inspeccion(id); return {estado: i.estado, version: i.version_servidor}; }", id_e)
            if fin['estado'] == 'sincronizado' and len(envios) > 1:
                break
            await asyncio.sleep(0.5)
        conc = await pg.evaluate('window.frutika.sync.conciliar(false)')
        hist = [h for h in reversed(await pg.evaluate("window.frutika.db.leerConfig('historial_sync')") or []) if h['enviados']]
        primera = {k: hist[0][k] for k in ('enviados', 'confirmados', 'errores')}  # el envío retenido
        servidor = next((v for v in (await (await pg.request.get(BASE + '/api/conciliacion/?dispositivo=' + conc['dispositivo'],
                         headers={'Authorization': 'Token ' + await pg.evaluate("window.frutika.db.leerConfig('token')")})).json())
                         if v['id'] == id_e), None)
        log['PR-26_edicion_durante_envio'] = {
            'brix_en_cada_envio': envios, 'primer_envio': primera, 'estado_final': fin,
            'brix_en_el_servidor': servidor['valores']['brix'] if servidor else None,
            'duplicados': conc['duplicados_en_servidor'], 'diferencias': conc['diferencias_de_contenido'],
            'aprobado': primera['confirmados'] == primera['enviados'] - 1 and len(envios) > 1
                        and list(envios[1].values()) == [14.5] and fin['estado'] == 'sincronizado' and servidor is not None
                        and float(servidor['valores']['brix']) == 14.5 and conc['duplicados_en_servidor'] == 0
                        and not conc['diferencias_de_contenido']}
        log['errores_js'] = errores_js
        await nav.close()
    salida = EV / f'requisitos_app_{time.strftime("%Y-%m-%d_%H%M")}.json'
    salida.write_text(json.dumps(log, ensure_ascii=False, indent=1))
    print(json.dumps(log, ensure_ascii=False, indent=1))

asyncio.run(main())
