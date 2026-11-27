"""PR-11b (KPI-04): sincronización de un turno de 60 registros con foto, de punta a punta, con la red controlada.

En cada repetición una tablet nueva (contexto de Chromium con la app real) ingresa, pierde la red, guarda 60
inspecciones con una foto de arándano de unos 300 KB cada una (17,9 MB en total, como el turno de la Tabla 46) y
vuelve a tener red con subida limitada. Se mide desde que vuelve la red hasta que el último registro y la última
foto quedan confirmados:
  - registro confirmado: el servidor respondió su estado y la tablet lo marcó «sincronizado»;
  - foto confirmada: el servidor respondió 201 (o 409 si ya la tenía) y la tablet la marcó «sincronizada».
Al final la tablet concilia con el servidor: faltantes, duplicados, diferencias de contenido y fotos faltantes.

Los registros se guardan con la misma función de la app que usa el formulario (db.guardarInspeccion), sin pasar
por la pantalla, porque lo medido es la sincronización y no el llenado del formulario.

Uso: python pruebas/sincronizacion/prueba_turno_red_limitada.py http://127.0.0.1:8000 --reps 5 --subida 5 --bajada 10 --latencia 20
     (agregar --variable para la red variable con un corte de 10 s)
"""
import argparse, base64, json, random, statistics, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('base', nargs='?', default='http://127.0.0.1:8000')
ap.add_argument('--reps', type=int, default=5)
ap.add_argument('--registros', type=int, default=60)
ap.add_argument('--subida', type=float, default=5, help='Mbps de subida')
ap.add_argument('--bajada', type=float, default=10, help='Mbps de bajada')
ap.add_argument('--latencia', type=float, default=20, help='ms agregados por el navegador a cada petición')
ap.add_argument('--variable', action='store_true',
                help='red variable: cada 5 s la subida cambia al azar entre 2 y 8 Mbps, y a los 15 s se corta 10 s')
ap.add_argument('--salida', default=None)
a = ap.parse_args()
AQUI = Path(__file__).resolve().parent
FOTOS = [base64.b64encode(p.read_bytes()).decode() for p in sorted((AQUI / 'fotos').glob('*.jpg'))]
EV = AQUI.parent / 'evidencias' / 'sincronizacion'
EV.mkdir(parents=True, exist_ok=True)
SALIDA = Path(a.salida) if a.salida else EV / f'turno_{"variable" if a.variable else f"{a.subida:g}mbps"}_{time.strftime("%Y-%m-%d_%H%M")}.json'
random.seed(11)

CREAR = """async ([n, fotos, lote]) => {
  const {db} = window.frutika;
  const cat = await db.leerConfig('catalogo');
  const {evaluar} = await import('/app/reglas.js');  // misma regla que usa el formulario
  const porId = Object.fromEntries(cat.defectos.map(d => [d.id, d.categoria]));
  const v = cat.variedades[0], m = cat.mercados[0];
  let bytes = 0;
  for (let i = 0; i < n; i++) {
    const ahora = new Date(Date.now() + i).toISOString();
    const valores = {mercado_id: m.id, muestra_g: 1000, temperatura_c: 12 + (i % 5), brix: 11 + (i % 3), firmeza: 70,
                     peso_fruto_g: 2.1, calibre_mm: 13, bloom_pct: 85, observaciones: 'turno ' + i};
    const defs = cat.defectos.slice(0, 2).map(d => ({tipo_defecto_id: d.id, gramos: 10}));
    const campos_ts = Object.fromEntries(Object.keys(valores).map(k => [k, ahora])); campos_ts.defectos = ahora;
    const insp = {id: crypto.randomUUID(), registrada_en: ahora,
      lote: {codigo: lote, variedad_id: v.id, productor: 'Productor turno', csg: '80001', guia_despacho: ''},
      valores, defectos: defs, campos_ts,
      rev: 1, estado: 'pendiente', motivo: '', resultado_local: evaluar(valores, defs.map(d => [porId[d.tipo_defecto_id], d.gramos]), cat.rangos[v.id] || {}, m), version_servidor: 0, resultado_servidor: null,
      actualizado_en: ahora};
    const bin = Uint8Array.from(atob(fotos[i % fotos.length]), c => c.charCodeAt(0));
    const blob = new Blob([bin], {type: 'image/jpeg'}); bytes += blob.size;
    await db.guardarInspeccion(insp, {id: crypto.randomUUID(), inspeccion_id: insp.id, blob, tomada_en: ahora, estado: 'pendiente'});
  }
  return bytes;
}"""
ESTADO = """async () => {
  const {db} = window.frutika;
  const ins = await db.inspecciones();
  const fotos = (await Promise.all(ins.map(i => db.fotosDe(i.id)))).flat();
  return {reg: ins.filter(i => i.estado === 'sincronizado').length, total: ins.length,
          fotos: fotos.filter(f => f.estado === 'sincronizada').length, fotos_total: fotos.length};
}"""

resultados = []
with sync_playwright() as p:
    nav = p.chromium.launch()
    for rep in range(1, a.reps + 1):
        ctx = nav.new_context(viewport={'width': 800, 'height': 1100})
        pg = ctx.new_page()
        errores_js = []
        pg.on('pageerror', lambda e: errores_js.append(str(e)))
        pg.goto(a.base + '/app/')
        pg.fill('[name=usuario]', 'operario1'); pg.fill('[name=clave]', 'frutika2026'); pg.click('#fIngreso button')
        pg.wait_for_selector('#vInicio.activa')
        pg.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000) if pg.evaluate(
            '!!navigator.serviceWorker.controller') else pg.reload()
        pg.wait_for_selector('#vInicio.activa')
        cdp = ctx.new_cdp_session(pg)
        cdp.send('Network.enable')
        sin_red = dict(offline=True, latency=0, downloadThroughput=-1, uploadThroughput=-1)
        cdp.send('Network.emulateNetworkConditions', sin_red)
        lote = f'T{time.strftime("%H%M")}{rep}'
        bytes_fotos = pg.evaluate(CREAR, [a.registros, FOTOS, lote])
        assert pg.evaluate(ESTADO)['total'] == a.registros
        # Vuelve la red con la velocidad controlada: el evento «online» inicia la sincronización de la app.
        con_red = dict(offline=False, latency=a.latencia, downloadThroughput=a.bajada * 1e6 / 8,
                       uploadThroughput=a.subida * 1e6 / 8)
        t0 = time.perf_counter()
        cdp.send('Network.emulateNetworkConditions', con_red)
        t_reg = t_fin = None
        cambios, prox, cortada = [], 5, False
        while time.perf_counter() - t0 < 900:
            e = pg.evaluate(ESTADO)
            ahora = time.perf_counter() - t0
            if a.variable and 15 <= ahora < 25 and not cortada:
                cdp.send('Network.emulateNetworkConditions', sin_red); cortada = True
                cambios.append({'t': round(ahora, 1), 'red': 'corte'})
            elif a.variable and ahora >= prox and not (15 <= ahora < 25):
                sube = round(random.uniform(2, 8), 1)
                cdp.send('Network.emulateNetworkConditions', dict(con_red, uploadThroughput=sube * 1e6 / 8))
                cambios.append({'t': round(ahora, 1), 'subida_mbps': sube}); prox = ahora + 5
            if t_reg is None and e['reg'] == a.registros:
                t_reg = round(ahora, 2)
            if e['reg'] == a.registros and e['fotos'] == a.registros:
                t_fin = round(ahora, 2); break
            time.sleep(0.2)
        cdp.send('Network.emulateNetworkConditions', dict(offline=False, latency=0, downloadThroughput=-1, uploadThroughput=-1))
        conc = pg.evaluate('window.frutika.sync.conciliar(false)')
        hist = pg.evaluate("window.frutika.db.leerConfig('historial_sync')") or []
        r = {'rep': rep, 'lote': lote, 'registros': a.registros, 'bytes_fotos': bytes_fotos,
             'segundos_registros': t_reg, 'segundos_total': t_fin, 'cumple_120s': t_fin is not None and t_fin <= 120,
             'envios': len(hist), 'cambios_de_red': cambios, 'errores_en_envios': [x for h in hist for x in h.get('errores', [])],
             'errores_js': errores_js,
             'conciliacion': {k: conc[k] for k in ('en_servidor_de_este_dispositivo', 'faltan_en_servidor',
                                                    'fotos_faltan_en_servidor', 'duplicados_en_servidor',
                                                    'diferencias_de_contenido')}}
        print(json.dumps(r, ensure_ascii=False))
        resultados.append(r)
        ctx.close()
    nav.close()

ts = [r['segundos_total'] for r in resultados if r['segundos_total'] is not None]
resumen = {'fecha': time.strftime('%Y-%m-%d %H:%M'), 'base': a.base,
           'red': {'variable': a.variable, 'subida_mbps': a.subida, 'bajada_mbps': a.bajada, 'latencia_navegador_ms': a.latencia},
           'repeticiones': len(resultados), 'completas': len(ts),
           'segundos_total': {'min': min(ts), 'mediana': statistics.median(ts), 'max': max(ts),
                              'desv_est': round(statistics.stdev(ts), 2) if len(ts) > 1 else 0} if ts else None,
           'segundos_registros_max': max(r['segundos_registros'] or 0 for r in resultados),
           'mb_por_turno': round(resultados[0]['bytes_fotos'] / 1e6, 1) if resultados else None,
           'resultados': resultados}
SALIDA.write_text(json.dumps(resumen, ensure_ascii=False, indent=1))
print('Resumen:', json.dumps({k: v for k, v in resumen.items() if k != 'resultados'}, ensure_ascii=False))
