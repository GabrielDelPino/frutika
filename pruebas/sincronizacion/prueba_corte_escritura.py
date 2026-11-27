"""PR-03b (KPI-03): cortes durante la escritura y el envío, con la app real en Chromium y el servidor de preproducción.

A. Corte en la tablet mientras guarda: la app guarda 60 inspecciones con foto sin red y, a un tiempo al azar, se
   mata el proceso del navegador (SIGKILL, como un cierre forzado o una tablet sin batería). Se vuelve a abrir el
   mismo perfil sin red y se revisa que cada registro esté completo, con su foto íntegra, o que no exista: ningún
   registro a medias ni fotos sueltas. Después vuelve la red, se sincroniza y se concilia.
B. Confirmación perdida: el servidor procesa el primer envío, pero la respuesta no llega a la tablet; la tablet
   reenvía y el servidor no debe duplicar.
C. Caída del servidor durante la escritura: cuando la transacción que guarda un envío de 50 registros lleva 0,15 s
   abierta, se matan los procesos de la aplicación (SIGKILL); la transacción se deshace, Gunicorn levanta procesos
   nuevos y la tablet reintenta.
En todos los casos se concilian identificadores y contenido entre la tablet y el servidor.

Uso: python pruebas/sincronizacion/prueba_corte_escritura.py http://127.0.0.1:8000 --corridas 5
"""
import argparse, base64, json, os, random, shutil, signal, subprocess, tempfile, threading, time
import psycopg
from pathlib import Path
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('base', nargs='?', default='http://127.0.0.1:8000')
ap.add_argument('--corridas', type=int, default=5)
ap.add_argument('--bd', default='host=127.0.0.1 port=5433 dbname=frutika user=postgres password=postgres',
                help='conexión de solo lectura para observar el servidor (administrador, sin RLS)')
a = ap.parse_args()
AQUI = Path(__file__).resolve().parent
FOTOS = [p.read_bytes() for p in sorted((AQUI / 'fotos').glob('*.jpg'))]
TAMANOS = {len(f) for f in FOTOS}
B64 = [base64.b64encode(f).decode() for f in FOTOS]
EV = AQUI.parent / 'evidencias' / 'sincronizacion'
EV.mkdir(parents=True, exist_ok=True)
random.seed(27)
BD = a.bd
CUENTA = ('select count(*) from calidad_inspeccion i join calidad_lote l on l.id = i.lote_id where l.codigo = %s')
TRANSACCION = ("select count(*) from pg_stat_activity where usename = 'frutika' and xact_start is not null "
               "and now() - xact_start > interval '150 milliseconds'")
POR_ENVIO = ('select count(*) from calidad_inspeccion i join calidad_lote l on l.id = i.lote_id where l.codigo = %s '
             'group by i.sincronizacion_id order by min(i.recibida_en)')

CREAR = """([n, fotos, lote]) => { window._guardados = 0; window._crear = (async () => {
  const {db} = window.frutika;
  const cat = await db.leerConfig('catalogo');
  const {evaluar} = await import('/app/reglas.js');  // misma regla que usa el formulario
  const porId = Object.fromEntries(cat.defectos.map(d => [d.id, d.categoria]));
  const v = cat.variedades[0], m = cat.mercados[0];
  for (let i = 0; i < n; i++) {
    const ahora = new Date(Date.now() + i).toISOString();
    const valores = {mercado_id: m.id, muestra_g: 1000, temperatura_c: 10 + (i % 7), brix: 11 + (i % 4), firmeza: 68 + i % 9,
                     peso_fruto_g: 2.2, calibre_mm: 13, bloom_pct: 85, observaciones: lote + '-' + i};
    const defs = cat.defectos.slice(0, 3).map((d, k) => ({tipo_defecto_id: d.id, gramos: 5 * (k + 1)}));
    const campos_ts = Object.fromEntries(Object.keys(valores).map(k => [k, ahora])); campos_ts.defectos = ahora;
    const insp = {id: crypto.randomUUID(), registrada_en: ahora,
      lote: {codigo: lote, variedad_id: v.id, productor: 'Productor corte', csg: '80001', guia_despacho: ''},
      valores, defectos: defs, campos_ts,
      rev: 1, estado: 'pendiente', motivo: '', resultado_local: evaluar(valores, defs.map(d => [porId[d.tipo_defecto_id], d.gramos]), cat.rangos[v.id] || {}, m), version_servidor: 0, resultado_servidor: null,
      actualizado_en: ahora};
    const bin = Uint8Array.from(atob(fotos[i % fotos.length]), c => c.charCodeAt(0));
    await db.guardarInspeccion(insp, {id: crypto.randomUUID(), inspeccion_id: insp.id,
      blob: new Blob([bin], {type: 'image/jpeg'}), tomada_en: ahora, estado: 'pendiente'});
    window._guardados = i + 1;
  }
})(); return true; }"""
REVISAR = """async () => {
  const {db} = window.frutika;
  const d = await db.abrir();
  const todas = (s) => new Promise(ok => { const r = d.transaction(s).objectStore(s).getAll(); r.onsuccess = () => ok(r.result); });
  const ins = await todas('inspecciones'), fotos = await todas('fotos');
  const ids = new Set(ins.map(i => i.id));
  const porInsp = {};
  for (const f of fotos) (porInsp[f.inspeccion_id] ||= []).push(f.blob.size);
  return {registros: ins.length, fotos: fotos.length,
          sin_foto: ins.filter(i => !porInsp[i.id]).length,
          fotos_sueltas: fotos.filter(f => !ids.has(f.inspeccion_id)).length,
          tamanos_foto: [...new Set(fotos.map(f => f.blob.size))],
          incompletos: ins.filter(i => !i.lote || !i.valores || !i.defectos || i.defectos.length !== 3).length};
}"""
ESTADO = """async () => { const {db} = window.frutika; const ins = await db.inspecciones();
  const f = (await Promise.all(ins.map(i => db.fotosDe(i.id)))).flat();
  return {total: ins.length, reg: ins.filter(i => i.estado === 'sincronizado').length,
          fotos: f.filter(x => x.estado === 'sincronizada').length}; }"""


def esperar_sincronizado(pg, limite=240):
    t0 = time.time()
    while time.time() - t0 < limite:
        e = pg.evaluate(ESTADO)
        if e['reg'] == e['total'] and e['fotos'] == e['total']:
            return round(time.time() - t0, 1), e
        time.sleep(0.3)
    return None, pg.evaluate(ESTADO)


def conciliar(pg):
    c = pg.evaluate('window.frutika.sync.conciliar(false)')
    return {k: c[k] for k in ('locales', 'en_servidor_de_este_dispositivo', 'faltan_en_servidor',
                              'fotos_faltan_en_servidor', 'duplicados_en_servidor', 'diferencias_de_contenido')}


def preparar(pg, usuario):
    pg.goto(a.base + '/app/')
    pg.fill('[name=usuario]', usuario); pg.fill('[name=clave]', 'frutika2026'); pg.click('#fIngreso button')
    pg.wait_for_selector('#vInicio.activa')
    pg.wait_for_function('navigator.serviceWorker.controller !== null', timeout=15000) if pg.evaluate(
        '!!navigator.serviceWorker.controller') else pg.reload()
    pg.wait_for_selector('#vInicio.activa')


def matar_navegador(perfil):
    pids = subprocess.run(['pgrep', '-f', f'user-data-dir={perfil}'], capture_output=True, text=True).stdout.split()
    for pid in pids:
        try:
            os.kill(int(pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
    return len(pids)


log = {'fecha': time.strftime('%Y-%m-%d %H:%M'), 'base': a.base, 'A_corte_en_la_tablet': [], 'B_confirmacion_perdida': None,
       'C_caida_del_servidor': None}
with sync_playwright() as p:
    # ---------- A. corte en la tablet durante la escritura ----------
    for k in range(1, a.corridas + 1):
        perfil = tempfile.mkdtemp(prefix='frutika_corte_')
        ctx = p.chromium.launch_persistent_context(perfil, viewport={'width': 800, 'height': 1100})
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        preparar(pg, 'operario2')
        ctx.set_offline(True)
        lote = f'K{time.strftime("%H%M")}{k}'
        pg.evaluate(CREAR, [60, B64, lote])
        corte = round(random.uniform(0.1, 0.8), 2)  # guardar los 60 toma cerca de 1 s: el corte cae a mitad de la escritura
        time.sleep(corte)
        guardados_antes = pg.evaluate('window._guardados')
        matados = matar_navegador(perfil)
        try:
            ctx.close()
        except Exception:
            pass
        time.sleep(1)
        # Se vuelve a abrir el mismo perfil sin red: la app abre desde el service worker.
        ctx = p.chromium.launch_persistent_context(perfil, viewport={'width': 800, 'height': 1100}, offline=True)
        pg = ctx.pages[0] if ctx.pages else ctx.new_page()
        pg.goto(a.base + '/app/'); pg.wait_for_selector('#vInicio.activa', timeout=15000)
        rev = pg.evaluate(REVISAR)
        ctx.set_offline(False)
        pg.evaluate("window.frutika.sync.sincronizar('prueba')")
        seg, est = esperar_sincronizado(pg)
        conc = conciliar(pg)
        r = {'corrida': k, 'lote': lote, 'corte_s': corte, 'guardados_segun_la_app_antes_del_corte': guardados_antes,
             'procesos_terminados': matados, 'tras_reabrir': rev,
             'integro': rev['sin_foto'] == 0 and rev['fotos_sueltas'] == 0 and rev['incompletos'] == 0
                        and set(rev['tamanos_foto']) <= TAMANOS and rev['registros'] >= guardados_antes,
             'segundos_sincronizar': seg, 'estado_final': est, 'conciliacion': conc,
             'aprobado': None}
        r['aprobado'] = bool(r['integro'] and seg is not None and not conc['faltan_en_servidor'] and conc['duplicados_en_servidor'] == 0
                             and not conc['diferencias_de_contenido'] and conc['fotos_faltan_en_servidor'] == 0
                             and conc['en_servidor_de_este_dispositivo'] == rev['registros'])
        print('A', json.dumps(r, ensure_ascii=False))
        log['A_corte_en_la_tablet'].append(r)
        ctx.close(); shutil.rmtree(perfil, ignore_errors=True)

    nav = p.chromium.launch()
    # ---------- B. confirmación perdida ----------
    ctx = nav.new_context(); pg = ctx.new_page(); preparar(pg, 'operario1'); ctx.set_offline(True)
    pg.evaluate(CREAR, [60, B64, f'B{time.strftime("%H%M")}']); pg.wait_for_function('window._guardados === 60')
    perdidas = []

    def perder_primera(route):
        if not perdidas:
            resp = route.fetch()  # el servidor procesa y responde...
            perdidas.append(resp.status)
            route.abort('connectionreset')  # ...pero la respuesta no llega a la tablet
        else:
            route.continue_()
    pg.route('**/api/sync/', perder_primera)
    ctx.set_offline(False)
    seg, est = esperar_sincronizado(pg, 120)
    pg.unroute('**/api/sync/')
    hist = pg.evaluate("window.frutika.db.leerConfig('historial_sync')") or []
    conc = conciliar(pg)
    log['B_confirmacion_perdida'] = {
        'respuesta_perdida_status': perdidas, 'segundos': seg, 'estado_final': est, 'conciliacion': conc,
        'errores_vistos_por_la_tablet': [e for h in hist for e in h.get('errores', [])],
        'aprobado': bool(seg is not None and conc['en_servidor_de_este_dispositivo'] == 60 and conc['duplicados_en_servidor'] == 0
                         and not conc['faltan_en_servidor'] and not conc['diferencias_de_contenido'])}
    print('B', json.dumps(log['B_confirmacion_perdida'], ensure_ascii=False))
    ctx.close()

    # ---------- C. caída del servidor durante la escritura ----------
    ctx = nav.new_context(); pg = ctx.new_page(); preparar(pg, 'supervisor'); ctx.set_offline(True)
    lote_c = f'C{time.strftime("%H%M")}'
    pg.evaluate(CREAR, [60, B64, lote_c]); pg.wait_for_function('window._guardados === 60')
    caidas, vigilando = [], []
    pid_maestro = int(Path('/tmp/gunicorn_azure.pid').read_text())

    def matar_trabajadores():
        hijos = subprocess.run(['pgrep', '-P', str(pid_maestro)], capture_output=True, text=True).stdout.split()
        for h in hijos:
            os.kill(int(h), signal.SIGKILL)
        caidas.append({'hora': time.strftime('%H:%M:%S'), 'procesos': len(hijos)})

    def vigilar():
        # Cada envío se guarda en una sola transacción (ATOMIC_REQUESTS). Se mata el servidor cuando esa transacción
        # lleva más de 0,15 s abierta, es decir, a mitad de la escritura de los 50 registros.
        with psycopg.connect(BD, autocommit=True) as c:
            for _ in range(1000):
                if c.execute(TRANSACCION).fetchone()[0]:
                    matar_trabajadores()
                    caidas[-1]['registros_visibles_al_caer'] = c.execute(CUENTA, (lote_c,)).fetchone()[0]
                    time.sleep(1)
                    caidas[-1]['registros_en_el_servidor_1_s_despues'] = c.execute(CUENTA, (lote_c,)).fetchone()[0]
                    return
                time.sleep(0.01)

    def caer_durante(route):
        if not caidas and not vigilando:
            vigilando.append(1); threading.Thread(target=vigilar).start()
        route.continue_()
    pg.route('**/api/sync/', caer_durante)
    ctx.set_offline(False)
    seg, est = esperar_sincronizado(pg, 180)
    pg.unroute('**/api/sync/')
    hist = pg.evaluate("window.frutika.db.leerConfig('historial_sync')") or []
    conc = conciliar(pg)
    with psycopg.connect(BD, autocommit=True) as c:
        por_envio = c.execute(POR_ENVIO, (lote_c,)).fetchall()
    log['C_caida_del_servidor'] = {
        'caidas': caidas, 'registros_por_envio_en_el_servidor': [n for (n,) in por_envio], 'segundos': seg, 'estado_final': est, 'conciliacion': conc,
        'errores_vistos_por_la_tablet': [e for h in hist for e in h.get('errores', [])],
        'aprobado': bool(seg is not None and conc['en_servidor_de_este_dispositivo'] == 60 and conc['duplicados_en_servidor'] == 0
                         and not conc['faltan_en_servidor'] and not conc['diferencias_de_contenido'])}
    print('C', json.dumps(log['C_caida_del_servidor'], ensure_ascii=False))
    ctx.close(); nav.close()

salida = EV / f'corte_escritura_{time.strftime("%Y-%m-%d_%H%M")}.json'
salida.write_text(json.dumps(log, ensure_ascii=False, indent=1))
print('Guardado en', salida)
