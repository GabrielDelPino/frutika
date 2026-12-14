// Cola de sincronización. Envía los registros pendientes en lotes, con el id generado en la tablet,
// y solo los marca como sincronizados cuando el servidor confirma. Si falla la red, reintenta con espera creciente.
import * as db from './db.js';

const LOTE = 50;
let enCurso = false, otraVez = false, espera = 5000, temporizador = null;
const oyentes = new Set();
export const alCambiar = (fn) => oyentes.add(fn);
const avisar = (e) => oyentes.forEach(fn => fn(e));

async function api(ruta, opciones = {}) {
  const token = await db.leerConfig('token');
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), opciones.timeout || 30000);
  try {
    const r = await fetch('/api/' + ruta, {
      ...opciones, signal: ctrl.signal,
      headers: { ...(opciones.headers || {}), ...(token ? { Authorization: 'Token ' + token } : {}) },
    });
    if (r.status === 401) { avisar({ tipo: 'sesion' }); throw new Error('Sesión expirada'); }
    return r;
  } finally { clearTimeout(t); }
}

export async function ingresar(usuario, clave) {
  const r = await fetch('/api/token/', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ username: usuario, password: clave }) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.detail || (d.non_field_errors || ['Usuario o contraseña incorrectos'])[0]);
  await db.guardarConfig('token', d.token);
  await db.guardarConfig('usuario', d);
  if (!(await db.leerConfig('dispositivo'))) {
    await db.guardarConfig('dispositivo', 'tablet-' + crypto.randomUUID().slice(0, 4));
  }
  await descargarCatalogo();
  return d;
}

export async function descargarCatalogo() {
  const r = await api('catalogo/');
  if (!r.ok) throw new Error('No se pudo descargar el catálogo');
  const c = await r.json();
  await db.guardarConfig('catalogo', c);
  return c;
}

function cuerpo(insp) {
  // Solo viajan las horas de los campos editados después de la última confirmación del servidor: así, si el
  // supervisor corrigió otro campo en el panel, ese campo no se toma como una edición de la tablet (PR-04b).
  const ts = insp.confirmado_en
    ? Object.fromEntries(Object.entries(insp.campos_ts || {}).filter(([, t]) => t > insp.confirmado_en))
    : insp.campos_ts;
  const c = { id: insp.id, registrada_en: insp.registrada_en, lote: insp.lote, valores: insp.valores,
    defectos: insp.defectos, campos_ts: ts };
  if (insp.sugerencia_vision) c.sugerencia_vision = insp.sugerencia_vision;   // spec 005: opcional
  return c;
}

export async function sincronizar(motivo = 'manual') {
  if (!navigator.onLine) return null;
  // Si ya hay un envío en curso, se repite al terminar: así no se pierde lo que quedó pendiente mientras tanto.
  if (enCurso) { otraVez = true; return null; }
  enCurso = true; otraVez = false;  // se marca antes de cualquier espera para que no corran dos envíos a la vez
  if (!(await db.leerConfig('token'))) { enCurso = false; return null; }
  avisar({ tipo: 'inicio' });
  const dispositivo = await db.leerConfig('dispositivo');
  const inicio = new Date(), t0 = performance.now();
  const resumen = { motivo, inicio: inicio.toISOString(), enviados: 0, confirmados: 0, rechazados: 0, fotos: 0, errores: [] };
  try {
    const recs = (await db.recepcionesPorEstado('pendiente')).sort((a, b) => a.recibida_en.localeCompare(b.recibida_en));
    for (let i = 0; i < recs.length; i += LOTE) {
      const grupo = recs.slice(i, i + LOTE);
      const revs = Object.fromEntries(grupo.map(g => [g.id, g.rev]));
      const r = await api('recepciones/', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ recepciones: grupo.map(({ id, codigo, variedad_id, productor, csg, guia_despacho, cuartel, peso_kg, bins, recibida_en }) =>
          ({ id, codigo, variedad_id, productor, csg, guia_despacho, cuartel, peso_kg, bins, recibida_en })) }) });
      if (!r.ok) throw new Error('El servidor respondió ' + r.status);
      const d = await r.json();
      resumen.enviados += grupo.length;
      for (let k = 0; k < d.resultados.length; k++) {
        const res = d.resultados[k], g = grupo[k];
        const actual = (await db.recepciones()).find(x => x.id === g.id);
        if (!actual || actual.rev !== revs[g.id]) continue;   // se editó mientras se enviaba: queda pendiente
        if (res.estado === 'rechazado') { resumen.rechazados++; await db.actualizarRecepcion(g.id, { estado: 'rechazado', motivo: res.motivo }); }
        else { resumen.confirmados++; await db.actualizarRecepcion(g.id, { estado: 'sincronizado', motivo: '' }); }
      }
    }
    const pendientes = (await db.porEstado('pendiente')).sort((a, b) => a.registrada_en.localeCompare(b.registrada_en));
    for (let i = 0; i < pendientes.length; i += LOTE) {
      const grupo = pendientes.slice(i, i + LOTE);
      const revs = Object.fromEntries(grupo.map(g => [g.id, g.rev]));
      const r = await api('sync/', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ dispositivo, registros: grupo.map(cuerpo) }) });
      if (!r.ok) throw new Error('El servidor respondió ' + r.status);
      const d = await r.json();
      resumen.enviados += grupo.length;
      for (const res of d.resultados) {
        const actual = await db.inspeccion(res.id);
        if (!actual || actual.rev !== revs[res.id]) continue; // se editó mientras se enviaba: queda pendiente
        if (res.estado === 'rechazado') {
          resumen.rechazados++;
          await db.actualizarInspeccion(res.id, { estado: 'rechazado', motivo: res.motivo });
        } else {
          resumen.confirmados++;
          await db.actualizarInspeccion(res.id, { estado: 'sincronizado', confirmado_en: new Date().toISOString(),
            version_servidor: res.version, estado_servidor: res.estado, resultado_servidor: res.resultado, motivo: '' });
        }
      }
    }
    for (const f of await db.fotosPendientes()) {
      const insp = await db.inspeccion(f.inspeccion_id);
      if (!insp || insp.estado !== 'sincronizado') continue;
      const fd = new FormData();
      fd.append('id', f.id); fd.append('inspeccion_id', f.inspeccion_id); fd.append('tomada_en', f.tomada_en);
      fd.append('archivo', f.blob, f.id + '.jpg');
      const r = await api('fotos/', { method: 'POST', body: fd, timeout: 60000 });
      if (r.ok) { await db.marcarFoto(f.id, 'sincronizada'); resumen.fotos++; }
      else if (r.status !== 409) resumen.errores.push('Foto ' + f.id + ': ' + r.status);
    }
    try { await descargarCatalogo(); } catch (e) { resumen.errores.push(e.message); }
    espera = 5000;
  } catch (e) {
    resumen.errores.push(e.name === 'AbortError' ? 'Tiempo de espera agotado' : e.message);
    espera = Math.min(espera * 2, 120000);
  } finally {
    resumen.fin = new Date().toISOString();
    resumen.ms = Math.round(performance.now() - t0);
    enCurso = false;
    const historial = (await db.leerConfig('historial_sync')) || [];
    historial.unshift(resumen);
    await db.guardarConfig('historial_sync', historial.slice(0, 50));
    avisar({ tipo: 'fin', resumen });
    if (otraVez && !resumen.errores.length) setTimeout(() => sincronizar(motivo), 0); else programar();
  }
  return resumen;
}

export async function programar() {
  clearTimeout(temporizador);
  const quedan = (await db.porEstado('pendiente')).length + (await db.fotosPendientes()).length
    + (await db.recepcionesPorEstado('pendiente')).length;
  if (quedan && navigator.onLine) temporizador = setTimeout(() => sincronizar('reintento'), espera);
}

export async function conciliar(reenviar = true) {
  const dispositivo = await db.leerConfig('dispositivo');
  // Solo los registros de esta tablet: es lo que ella puede comparar y reenviar.
  const r = await api('conciliacion/?dispositivo=' + encodeURIComponent(dispositivo));
  if (!r.ok) throw new Error('No se pudo consultar el servidor');
  const remotos = await r.json();
  const locales = await db.inspecciones();
  const mapa = new Map(remotos.map(x => [x.id, x]));
  const faltan = locales.filter(l => l.estado === 'sincronizado' && !mapa.has(l.id)).map(l => l.id);
  const pendientes = locales.filter(l => l.estado !== 'sincronizado').length;
  // Un duplicado es el mismo registro (mismo dispositivo y misma hora de registro) guardado con dos id distintos.
  // Dos inspecciones distintas pueden tener los mismos valores; por eso no se comparan los valores.
  const claves = new Set();
  let duplicados = 0;
  for (const x of remotos) {
    const k = x.dispositivo + '|' + new Date(x.registrada_en).getTime();
    if (claves.has(k)) duplicados++; else claves.add(k);
  }
  // Contenido: cada registro sincronizado debe tener en el servidor los mismos valores que en la tablet.
  const n = (v) => (v === null || v === undefined || v === '' ? null : Number(v));
  const defs = (ds) => JSON.stringify(ds.map(d => [String(d[0] ?? d.tipo_defecto_id), n(d[1] ?? d.gramos)]).sort());
  const distintos = [];
  for (const l of locales.filter(x => x.estado === 'sincronizado' && mapa.has(x.id))) {
    const r = mapa.get(l.id).valores;
    const iguales = ['muestra_g', 'temperatura_c', 'brix', 'firmeza', 'peso_fruto_g', 'calibre_mm', 'bloom_pct']
      .every(c => n(r[c]) === n(c === 'muestra_g' ? (l.valores[c] ?? 1000) : l.valores[c]))
      && (r.mercado_id || null) === (l.valores.mercado_id || null)
      && (r.observaciones || '') === (l.valores.observaciones || '')
      && defs(r.defectos) === defs(l.defectos);
    if (!iguales) distintos.push(l.id);
  }
  // Fotos: cada foto ya enviada de un registro que sí está en el servidor debe figurar allí.
  const fotosFaltan = [];
  for (const l of locales.filter(x => x.estado === 'sincronizado' && mapa.has(x.id))) {
    const enServidor = new Set(mapa.get(l.id).fotos || []);
    for (const f of await db.fotosDe(l.id)) if (f.estado === 'sincronizada' && !enServidor.has(f.id)) fotosFaltan.push(f.id);
  }
  // Tras una restauración del servidor a un estado anterior, lo confirmado después del respaldo ya no está:
  // esos registros (y sus fotos) vuelven a pendiente y se reenvían. No duplican porque conservan su id.
  if (reenviar && faltan.length) {
    for (const id of faltan) {
      await db.actualizarInspeccion(id, { estado: 'pendiente', motivo: 'Reenviado tras conciliación' });
      for (const f of await db.fotosDe(id)) await db.marcarFoto(f.id, 'pendiente');
    }
  }
  if (reenviar) for (const id of fotosFaltan) await db.marcarFoto(id, 'pendiente');
  if (reenviar && (faltan.length || fotosFaltan.length)) sincronizar('conciliación');
  return { fecha: new Date().toISOString(), dispositivo, locales: locales.length, pendientes,
    sincronizados_locales: locales.length - pendientes,
    en_servidor_de_este_dispositivo: remotos.length, faltan_en_servidor: faltan, reenviados: reenviar ? faltan.length : 0, fotos_faltan_en_servidor: fotosFaltan.length, duplicados_en_servidor: duplicados, diferencias_de_contenido: distintos };
}

window.addEventListener('online', () => sincronizar('red disponible'));
