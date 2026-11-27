"""PR-12c (SLA): tres tablets reales sincronizando a la vez y carga completa del panel en el navegador.

Tres contextos de Chromium con la app real (tres tablets) guardan sin red un turno de 60 registros con foto cada
uno y recuperan la red al mismo tiempo, con 5 Mbps de subida cada una. Mientras tanto, Locust simula 10 usuarios
del panel (solo la clase Panel del locustfile) y un cuarto navegador, el del supervisor, abre las páginas del panel
y mide dos tiempos por página con Navigation Timing:
  - API: desde que el navegador pide la página hasta que llega el primer byte (respuesta del servidor);
  - carga completa: desde que se pide hasta el evento load, con HTML, CSS, JavaScript e imágenes.
Se mide primero sin carga (referencia) y después durante la sincronización de las tres tablets.

Uso (con pruebas/carga/entorno_azure.sh iniciado):
  python pruebas/carga/prueba_tablets_y_panel.py http://127.0.0.1:8000
"""
import asyncio, base64, json, os, statistics, subprocess, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000'
RAIZ = Path(__file__).resolve().parents[2]
FOTOS = [base64.b64encode(p.read_bytes()).decode() for p in sorted((RAIZ / 'pruebas/sincronizacion/fotos').glob('*.jpg'))]
EV = RAIZ / 'pruebas/evidencias/carga_azure'
CREAR = (RAIZ / 'pruebas/sincronizacion/prueba_turno_red_limitada.py').read_text().split('CREAR = """')[1].split('"""')[0]
ESTADO = """async () => { const {db} = window.frutika; const ins = await db.inspecciones();
  const f = (await Promise.all(ins.map(i => db.fotosDe(i.id)))).flat();
  return {total: ins.length, reg: ins.filter(i => i.estado === 'sincronizado').length,
          fotos: f.filter(x => x.estado === 'sincronizada').length}; }"""
TIEMPOS = """() => { const n = performance.getEntriesByType('navigation')[0];
  return {api_ms: Math.round(n.responseStart - n.requestStart), completa_ms: Math.round(n.loadEventEnd - n.startTime)}; }"""
PAGINAS = [('Inicio', '/panel/'), ('Lista (300 filas)', '/panel/inspecciones/'), ('Filtro por lote', '/panel/inspecciones/?lote=V00042'),
           ('Detalle', None), ('Trazabilidad', '/panel/trazabilidad/?lote=V00042'), ('Alertas', '/panel/alertas/')]
SIN_RED = dict(offline=True, latency=0, downloadThroughput=-1, uploadThroughput=-1)
RED_5 = dict(offline=False, latency=20, downloadThroughput=10e6 / 8, uploadThroughput=5e6 / 8)


async def tablet(nav, usuario, n):
    ctx = await nav.new_context(viewport={'width': 800, 'height': 1100}); pg = await ctx.new_page()
    await pg.goto(BASE + '/app/')
    await pg.fill('[name=usuario]', usuario); await pg.fill('[name=clave]', 'frutika2026'); await pg.click('#fIngreso button')
    await pg.wait_for_selector('#vInicio.activa')
    await pg.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000)
    cdp = await ctx.new_cdp_session(pg); await cdp.send('Network.enable')
    await cdp.send('Network.emulateNetworkConditions', SIN_RED)
    await pg.evaluate(CREAR, [60, FOTOS, f'S{time.strftime("%H%M")}{n}'])
    return ctx, pg, cdp


async def sincronizar(pg, cdp):
    t0 = time.perf_counter(); await cdp.send('Network.emulateNetworkConditions', RED_5); t_reg = None
    while time.perf_counter() - t0 < 600:
        e = await pg.evaluate(ESTADO)
        if t_reg is None and e['reg'] == e['total']:
            t_reg = round(time.perf_counter() - t0, 1)
        if e['reg'] == e['total'] and e['fotos'] == e['total']:
            break
        await asyncio.sleep(0.25)
    total = round(time.perf_counter() - t0, 1)
    c = await pg.evaluate('window.frutika.sync.conciliar(false)')
    hist = await pg.evaluate("window.frutika.db.leerConfig('historial_sync')") or []
    return {'segundos_registros': t_reg, 'segundos_total': total, 'en_servidor': c['en_servidor_de_este_dispositivo'],
            'faltan': len(c['faltan_en_servidor']), 'duplicados': c['duplicados_en_servidor'],
            'diferencias': len(c['diferencias_de_contenido']), 'fotos_faltan': c['fotos_faltan_en_servidor'],
            'errores': [x for h in hist for x in h.get('errores', [])]}


async def panel(nav, rondas, detener=None):
    ctx = await nav.new_context(viewport={'width': 1366, 'height': 900}); pg = await ctx.new_page()
    await pg.goto(BASE + '/panel/ingresar/'); await pg.fill('[name=username]', 'supervisor'); await pg.fill('[name=password]', 'frutika2026')
    await pg.click('button'); await pg.wait_for_url('**/panel/')
    await pg.goto(BASE + '/panel/inspecciones/')
    detalle = await pg.eval_on_selector('table a', 'a => a.getAttribute("href")')
    med = {p: [] for p, _ in PAGINAS}
    for r in range(rondas):
        for nombre, ruta in PAGINAS:
            await pg.goto(BASE + (ruta or detalle), wait_until='load')
            med[nombre].append(await pg.evaluate(TIEMPOS))
        if detener and detener.is_set():
            break
    await ctx.close()
    return med


def resumir(med):
    p95 = lambda v: sorted(v)[max(0, round(0.95 * len(v)) - 1)]
    return {p: {'n': len(v), 'api_p50': statistics.median(x['api_ms'] for x in v), 'api_p95': p95([x['api_ms'] for x in v]),
                'completa_p50': statistics.median(x['completa_ms'] for x in v), 'completa_p95': p95([x['completa_ms'] for x in v])}
            for p, v in med.items()}


async def main():
    log = {'fecha': time.strftime('%Y-%m-%d %H:%M'), 'base': BASE}
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        log['panel_sin_carga'] = resumir(await panel(nav, 5))
        print('Sin carga:', json.dumps(log['panel_sin_carga'], ensure_ascii=False))
        tabs = [await tablet(nav, u, k) for k, u in enumerate(['operario1', 'operario2', 'supervisor'], 1)]
        locust = subprocess.Popen([os.environ.get('LOCUST', '/opt/venv314/bin/locust'), '-f',
                                   str(RAIZ / 'pruebas/carga/locustfile.py'), '--headless', '-u', '10', '-r', '3', '-t', '600s',
                                   '--host', BASE, '--csv', str(EV / 'pr12c_locust'), 'Panel'],
                                  env={**os.environ, 'PANEL': '10'}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        await asyncio.sleep(20)  # los 10 usuarios del panel ya están conectados
        fin = asyncio.Event()
        med_panel = asyncio.create_task(panel(nav, 1000, fin))
        t0 = time.perf_counter()
        res = await asyncio.gather(*[sincronizar(pg, cdp) for _, pg, cdp in tabs])
        log['tres_tablets_simultaneas'] = {'segundos_hasta_la_ultima': round(time.perf_counter() - t0, 1), 'tablets': res}
        fin.set()
        log['panel_durante_la_sincronizacion'] = resumir(await med_panel)
        locust.terminate(); locust.wait()
        await nav.close()
    log['aprobado'] = all(r['segundos_total'] <= 120 and r['faltan'] == 0 and r['duplicados'] == 0 and r['diferencias'] == 0
                          for r in res) and all(v['completa_p95'] <= 3000 for v in log['panel_durante_la_sincronizacion'].values())
    salida = EV / f'pr12c_tablets_y_panel_{time.strftime("%Y-%m-%d_%H%M")}.json'
    salida.write_text(json.dumps(log, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in log.items() if k != 'panel_sin_carga'}, ensure_ascii=False, indent=1))

asyncio.run(main())
