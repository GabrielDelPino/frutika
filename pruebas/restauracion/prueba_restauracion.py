"""Prueba de restauración (PR-13): respaldo, pérdida de la base, restauración y reenvío desde las tablets.

Dos tablets (contextos de navegador con la app real) registran 5 inspecciones cada una y sincronizan; se
toma el respaldo; registran 5 más con foto y sincronizan (quedan solo en el servidor, no en el respaldo);
se borra la base y se restaura el respaldo; cada tablet concilia y reenvía lo que falta.
Se mide el tiempo de cada paso y se verifica: 0 pérdidas, 0 duplicados, 0 diferencias de contenido.

Uso (servidor local): python pruebas/restauracion/prueba_restauracion.py http://127.0.0.1:8000
Los comandos de respaldo, restauración y reinicio se leen de las variables CMD_RESPALDO, CMD_RESTAURAR,
CMD_DETENER y CMD_INICIAR (en Docker: docker compose exec db pg_dump ... / docker compose stop web ...)."""
import json, os, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8000'
AQUI = Path(__file__).resolve().parent
EV = AQUI.parent / 'evidencias'
FOTO = str(AQUI / 'foto_prueba.jpg')
R = '/tmp/frutika_respaldo.dump'
CMD = {
    'respaldo': os.environ.get('CMD_RESPALDO', f'pg_dump -h localhost -U postgres -Fc -f {R} frutika'),
    'detener': os.environ.get('CMD_DETENER', 'pkill -f "[g]unicorn frutika"; sleep 1'),
    'borrar': os.environ.get('CMD_BORRAR', 'dropdb -h localhost -U postgres --force frutika'),
    'restaurar': os.environ.get('CMD_RESTAURAR', f'createdb -h localhost -U postgres -O frutika frutika && '
                                                 f'pg_restore -h localhost -U postgres -d frutika {R}'),
    'iniciar': os.environ.get('CMD_INICIAR', '/tmp/iniciar_web.sh'),
}
PRE = 'R' + time.strftime('%H%M%S')  # prefijo de lote propio de esta corrida
log = {'fecha': time.strftime('%Y-%m-%d %H:%M:%S'), 'pasos': []}


def paso(nombre, **datos):
    log['pasos'].append({'hora': time.strftime('%H:%M:%S'), 'paso': nombre, **datos}); print(nombre, datos or '')


def ejecutar(clave):
    t0 = time.time()
    r = subprocess.run(CMD[clave], shell=True, capture_output=True, text=True)
    assert r.returncode == 0, (clave, r.stderr)
    return round(time.time() - t0, 2)


def ingresar(nav, usuario):
    ctx = nav.new_context(viewport={'width': 800, 'height': 1100})
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: print('ERROR JS', usuario, e))
    pg.goto(BASE + '/app/')
    pg.fill('[name=usuario]', usuario); pg.fill('[name=clave]', 'frutika2026'); pg.click('#fIngreso button')
    pg.wait_for_selector('#vInicio.activa')
    return pg


def registrar(pg, lote, n, foto=False):
    for i in range(n):
        for intento in range(3):  # el primer clic puede llegar mientras la app termina de cargar
            pg.click('#btnNueva')
            try:
                pg.wait_for_selector('#vForm.activa', timeout=5000); break
            except Exception:
                print('reintento formulario', lote, pg.evaluate("[...document.querySelectorAll('.activa')].map(e => e.id)"))
        pg.fill('[name=lote_codigo]', lote); pg.select_option('[name=variedad_id]', label='Legacy')
        pg.select_option('[name=mercado_id]', index=1)
        for k, v in {'temperatura_c': '9.5', 'brix': str(11 + i), 'firmeza': '70', 'peso_fruto_g': '2.1',
                     'calibre_mm': '14', 'bloom_pct': '85'}.items():
            pg.fill(f'[name={k}]', v)
        pg.query_selector_all('#defCalidad [data-defecto]')[0].fill(str(5 * (i + 1)))
        if foto:
            pg.set_input_files('[name=foto]', FOTO); pg.wait_for_selector('#vistaFoto:not([hidden])')
        pg.click('#btnGuardar'); pg.wait_for_selector('#vInicio.activa')


def sincronizar(pg):
    """Pide un envío y espera a que no quede nada pendiente en la tablet (inspecciones ni fotos)."""
    pg.evaluate("document.querySelector('#btnSync').click()")
    for _ in range(120):
        n = pg.evaluate("""(async () => { const m = await import('/app/db.js');
            return (await m.porEstado('pendiente')).length + (await m.fotosPendientes()).length; })()""")
        if n == 0:
            return
        time.sleep(0.5)
    raise TimeoutError('Quedaron registros pendientes en la tablet')


def conciliar(pg):
    pg.evaluate("document.querySelector('#diag').textContent = ''; document.querySelector('#btnConciliar').click()")
    pg.wait_for_function("document.querySelector('#diag').textContent.startsWith('{')", timeout=30000)
    return json.loads(pg.text_content('#diag'))


def contar_servidor():
    sql = ("select count(*), count(distinct id), (select count(*) from calidad_foto f join calidad_inspeccion i "
           "on i.id=f.inspeccion_id where i.lote_id in (select id from calidad_lote where codigo like '" + PRE + "%')) "
           "from calidad_inspeccion where lote_id in (select id from calidad_lote where codigo like '" + PRE + "%')")
    r = subprocess.run(['psql', '-h', 'localhost', '-U', 'postgres', '-d', 'frutika', '-tAc', sql],
                       capture_output=True, text=True)
    total, distintos, fotos = r.stdout.strip().split('|')
    return {'inspecciones': int(total), 'ids_distintos': int(distintos), 'fotos': int(fotos)}


with sync_playwright() as p:
    nav = p.chromium.launch()
    A, B = ingresar(nav, 'operario1'), ingresar(nav, 'operario2')
    for pg, lote in ((A, PRE + '-A1'), (B, PRE + '-B1')):
        registrar(pg, lote, 5); sincronizar(pg)
    paso('Antes del respaldo: 5 inspecciones por tablet confirmadas', servidor=contar_servidor())
    paso('Respaldo tomado (pg_dump formato custom)', segundos=ejecutar('respaldo'),
         tamano_mb=round(os.path.getsize(R) / 2**20, 1) if os.path.exists(R) else None)
    for pg, lote in ((A, PRE + '-A2'), (B, PRE + '-B2')):
        registrar(pg, lote, 5, foto=True); sincronizar(pg)
    antes = contar_servidor()
    if os.environ.get('DEPURAR'):
        for pgx in (A, B): print('FOTOS', pgx.evaluate("(async () => { const m = await import('/app/db.js'); const r = []; for (const i of await m.inspecciones()) for (const f of await m.fotosDe(i.id)) r.push([i.lote.codigo, f.estado]); return r; })()"))
    paso('Después del respaldo: 5 inspecciones más por tablet, con foto, confirmadas', servidor=antes)
    t_incidente = time.time()
    paso('Incidente simulado: se detiene la aplicación y se borra la base', segundos=ejecutar('detener') + ejecutar('borrar'))
    paso('Base restaurada desde el respaldo', segundos=ejecutar('restaurar'), servidor=contar_servidor())
    paso('Aplicación iniciada', segundos=ejecutar('iniciar'))
    t_servicio = time.time()
    resultados = {}
    for nombre, pg in (('tablet A', A), ('tablet B', B)):
        c = conciliar(pg)
        paso(f'{nombre}: conciliación detecta faltantes y los reenvía', faltan=len(c['faltan_en_servidor']),
             fotos_faltan=c['fotos_faltan_en_servidor'],
             reenviados=c['reenviados'])
        sincronizar(pg)
        resultados[nombre] = conciliar(pg)
    t_fin = time.time()
    despues = contar_servidor()
    paso('Después del reenvío', servidor=despues)
    if os.environ.get('DEPURAR'):
        for pgx in (A, B): print('FIN', pgx.evaluate("(async () => { const m = await import('/app/db.js'); const r = []; for (const i of await m.inspecciones()) for (const f of await m.fotosDe(i.id)) r.push([i.lote.codigo, i.estado, f.estado]); return [r.filter(x => x[0].endsWith('2')), (await m.leerConfig('historial_sync')).slice(0, 3)]; })()"))
    for nombre, c in resultados.items():
        if c['faltan_en_servidor'] and os.environ.get('DEPURAR'):
            pgx = A if nombre == 'tablet A' else B
            print('LOCAL', pgx.evaluate("(async () => { const m = await import('/app/db.js'); return (await m.inspecciones()).map(x => [x.id.slice(0,8), x.lote.codigo, x.estado]); })()"))
            print('SERVIDOR', subprocess.run(['psql', '-h', 'localhost', '-U', 'postgres', '-d', 'frutika', '-tAc',
                  "select left(i.id::text,8), l.codigo, i.dispositivo from calidad_inspeccion i join calidad_lote l on l.id=i.lote_id where l.codigo like '" + PRE + "%' order by 2"], capture_output=True, text=True).stdout)
            print('DEPURAR', c['faltan_en_servidor'], subprocess.run(['psql', '-h', 'localhost', '-U', 'postgres', '-d', 'frutika', '-tAc',
                  "select id, dispositivo from calidad_inspeccion where id in ('" + "','".join(c['faltan_en_servidor']) + "')"], capture_output=True, text=True).stdout)
        paso(f'{nombre}: segunda conciliación', faltan=len(c['faltan_en_servidor']), fotos_faltan=c['fotos_faltan_en_servidor'],
             duplicados=c['duplicados_en_servidor'], diferencias=len(c['diferencias_de_contenido']))
        assert not c['faltan_en_servidor'] and not c['fotos_faltan_en_servidor'] and c['duplicados_en_servidor'] == 0 and not c['diferencias_de_contenido']
    assert despues == antes and despues['inspecciones'] == despues['ids_distintos'] == 20 and despues['fotos'] == 10
    log['resumen'] = {'servicio_restablecido_s': round(t_servicio - t_incidente, 1),
                      'datos_completos_s': round(t_fin - t_incidente, 1),
                      'perdidos': 0, 'duplicados': 0, 'diferencias_de_contenido': 0}
    A.screenshot(path=str(EV / 'restauracion_tablet_a.png'), full_page=True)
    nav.close()
(EV / f"restauracion_{time.strftime('%Y-%m-%d')}_{PRE}.json").write_text(json.dumps(log, ensure_ascii=False, indent=1))
print('OK', log['resumen'])
