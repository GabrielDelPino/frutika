// Interfaz de la aplicación de terreno. Todo se guarda primero en la tablet; la red solo se usa para sincronizar.
import * as db from './db.js';
import * as sync from './sync.js';
import { evaluar, PARAMETROS } from './reglas.js';

const $ = (s) => document.querySelector(s);
const CAMPOS = ['mercado_id', 'muestra_g', 'temperatura_c', 'brix', 'firmeza', 'peso_fruto_g', 'calibre_mm', 'bloom_pct', 'observaciones'];
let catalogo = null, editando = null, fotoNueva = null;

function aviso(texto, ms = 2600) {
  const a = $('#aviso'); a.textContent = texto; a.hidden = false;
  clearTimeout(aviso.t); aviso.t = setTimeout(() => (a.hidden = true), ms);
}
function mostrar(id) {
  document.querySelectorAll('.vista').forEach(v => v.classList.toggle('activa', v.id === id));
  window.scrollTo(0, 0);
}
const fecha = (iso) => iso ? new Date(iso).toLocaleString('es-CL', { dateStyle: 'short', timeStyle: 'short' }) : '—';

async function estado() {
  const red = $('#estadoRed');
  red.textContent = navigator.onLine ? 'En línea' : 'Sin conexión';
  red.className = 'chip ' + (navigator.onLine ? 'on' : 'off');
  const p = (await db.porEstado('pendiente')).length;
  const r = (await db.porEstado('rechazado')).length;
  $('#estadoCola').textContent = `${p} pendiente${p === 1 ? '' : 's'}` + (r ? ` · ${r} rechazado${r === 1 ? '' : 's'}` : '');
}

async function inicio() {
  catalogo = await db.leerConfig('catalogo');
  const u = await db.leerConfig('usuario');
  $('#hdrUsuario').textContent = u ? `${u.usuario} · ${u.cliente}` : '';
  const hist = (await db.leerConfig('historial_sync')) || [];
  $('#ultimaSync').textContent = hist.length
    ? `Última sincronización: ${fecha(hist[0].fin)} · ${hist[0].confirmados} confirmados en ${(hist[0].ms / 1000).toFixed(1)} s` + (hist[0].errores.length ? ` · ${hist[0].errores[0]}` : '')
    : 'Aún no se ha sincronizado.';
  const regs = await db.inspecciones();
  const nombreVar = Object.fromEntries((catalogo?.variedades || []).map(v => [v.id, v.nombre]));
  $('#lista').innerHTML = regs.length ? regs.map(r => `
    <div class="item" data-id="${r.id}">
      <div><b>${r.lote.codigo}</b> · ${nombreVar[r.lote.variedad_id] || ''}
        <small>${fecha(r.registrada_en)} · <span class="${r.resultado_servidor || r.resultado_local.resultado}">${r.resultado_servidor || r.resultado_local.resultado}</span>
        ${r.resultado_local.fuera_de_rango ? ' · <span class="alerta">con alertas</span>' : ''}${r.motivo ? ` · <span class="error">${r.motivo}</span>` : ''}</small></div>
      <span class="estado ${r.estado}">${r.estado}</span>
    </div>`).join('') : '<p class="nota">No hay registros. Pulse “Nueva inspección”.</p>';
  document.querySelectorAll('.item').forEach(el => el.onclick = () => abrirFormulario(el.dataset.id));
  await estado();
  mostrar('vInicio');
}

function opciones(sel, items, texto) {
  sel.innerHTML = '<option value="">Seleccione…</option>' + items.map(i => `<option value="${i.id}">${texto(i)}</option>`).join('');
}

async function abrirFormulario(id = null) {
  catalogo = await db.leerConfig('catalogo');
  if (!catalogo) { aviso('Falta el catálogo: conéctese una vez para descargarlo.'); return; }
  const f = $('#fInsp'); f.reset(); fotoNueva = null; $('#vistaFoto').hidden = true;
  opciones(f.variedad_id, catalogo.variedades, v => v.nombre);
  opciones(f.mercado_id, catalogo.mercados, m => `${m.nombre} (inspección ${m.inspeccion_sag === 'usda' ? 'USDA' : 'origen'})`);
  for (const cat of ['calidad', 'condicion']) {
    $(cat === 'calidad' ? '#defCalidad' : '#defCondicion').innerHTML = catalogo.defectos.filter(d => d.categoria === cat)
      .map(d => `<label>${d.codigo} ${d.nombre}<input type="number" step="0.1" min="0" inputmode="decimal" data-defecto="${d.id}"></label>`).join('');
  }
  editando = id ? await db.inspeccion(id) : null;
  if (editando) {
    const e = editando;
    f.lote_codigo.value = e.lote.codigo; f.variedad_id.value = e.lote.variedad_id; f.productor.value = e.lote.productor || '';
    f.csg.value = e.lote.csg || ''; f.guia_despacho.value = e.lote.guia_despacho || '';
    for (const c of CAMPOS) if (f[c]) f[c].value = e.valores[c] ?? '';
    for (const d of e.defectos) { const inp = f.querySelector(`[data-defecto="${d.tipo_defecto_id}"]`); if (inp) inp.value = d.gramos; }
    const sincronizado = e.estado === 'sincronizado';
    ['lote_codigo', 'variedad_id', 'productor', 'csg', 'guia_despacho'].forEach(n => (f[n].disabled = sincronizado));
    const fotos = await db.fotosDe(e.id);
    if (fotos.length) { $('#vistaFoto').src = URL.createObjectURL(fotos[0].blob); $('#vistaFoto').hidden = false; }
  } else {
    ['lote_codigo', 'variedad_id', 'productor', 'csg', 'guia_despacho'].forEach(n => (f[n].disabled = false));
  }
  recalcular();
  mostrar('vForm');
}

function leerFormulario() {
  const f = $('#fInsp');
  const valores = {};
  for (const c of CAMPOS) valores[c] = f[c].value === '' ? null : (c === 'mercado_id' || c === 'observaciones' ? f[c].value : Number(f[c].value));
  if (valores.observaciones === null) valores.observaciones = '';
  const defectos = [...f.querySelectorAll('[data-defecto]')].filter(i => i.value !== '' && Number(i.value) > 0)
    .map(i => ({ tipo_defecto_id: i.dataset.defecto, gramos: Number(i.value) }));
  const lote = { codigo: f.lote_codigo.value.trim().toUpperCase(), variedad_id: f.variedad_id.value,
    productor: f.productor.value.trim(), csg: f.csg.value.trim(), guia_despacho: f.guia_despacho.value.trim() };
  return { valores, defectos, lote };
}

function recalcular() {
  const f = $('#fInsp');
  const { valores, defectos, lote } = leerFormulario();
  const cat = Object.fromEntries(catalogo.defectos.map(d => [d.id, d.categoria]));
  const mercado = catalogo.mercados.find(m => m.id === valores.mercado_id) || null;
  $('#infoMercado').textContent = mercado ? `Tolerancias: calidad ${mercado.tolerancia_calidad_pct} %, condición ${mercado.tolerancia_condicion_pct} %, total ${mercado.tolerancia_total_pct} %${mercado.calibre_min_mm ? `, calibre mínimo ${mercado.calibre_min_mm} mm` : ''}.` : '';
  try {
    const r = evaluar(valores, defectos.map(d => [cat[d.tipo_defecto_id], d.gramos]), catalogo.rangos[lote.variedad_id] || {}, mercado);
    Object.keys(PARAMETROS).forEach(p => f[p].classList.toggle('fuera', r.alertas.some(a => a.parametro === p)));
    $('#resumen').innerHTML = `<div class="pcts"><div><b>${r.sin_dano_pct.toFixed(1)} %</b>Sin daño</div><div><b>${r.defectos_calidad_pct.toFixed(1)} %</b>Calidad</div><div><b>${r.defectos_condicion_pct.toFixed(1)} %</b>Condición</div></div>
      <div class="resultado ${r.resultado}">${mercado ? r.resultado : 'Seleccione el destino'}</div>
      <div class="alertas">${r.alertas.map(a => `<div class="${a.tipo}">${a.mensaje}</div>`).join('') || '<span class="ok">Sin alertas</span>'}</div>`;
    return r;
  } catch (e) {
    $('#resumen').innerHTML = `<div class="error">${e.message}</div>`;
    return null;
  }
}

async function comprimir(archivo) {
  try {
    const img = await createImageBitmap(archivo);
    const escala = Math.min(1, 1280 / Math.max(img.width, img.height));
    const c = document.createElement('canvas');
    c.width = Math.round(img.width * escala); c.height = Math.round(img.height * escala);
    c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
    return await new Promise(ok => c.toBlob(b => ok(b || archivo), 'image/jpeg', 0.7));
  } catch (e) { return archivo; }
}

async function guardar(ev) {
  ev.preventDefault();
  const f = $('#fInsp');
  if (!f.reportValidity()) return;
  const r = recalcular();
  if (!r) { aviso('Revise los gramos de defectos'); return; }
  const { valores, defectos, lote } = leerFormulario();
  const ahora = new Date().toISOString();
  const prev = editando;
  const campos_ts = { ...(prev?.campos_ts || {}) };
  for (const c of CAMPOS) if (!prev || JSON.stringify(prev.valores[c] ?? null) !== JSON.stringify(valores[c] ?? null)) campos_ts[c] = ahora;
  const norm = (ds) => JSON.stringify([...ds].sort((a, b) => a.tipo_defecto_id.localeCompare(b.tipo_defecto_id)));
  if (!prev || norm(prev.defectos) !== norm(defectos)) campos_ts.defectos = ahora;
  const insp = {
    id: prev?.id || crypto.randomUUID(), registrada_en: prev?.registrada_en || ahora, lote: prev?.estado === 'sincronizado' ? prev.lote : lote,
    valores, defectos, campos_ts, rev: (prev?.rev || 0) + 1, estado: 'pendiente', motivo: '', resultado_local: r,
    version_servidor: prev?.version_servidor || 0, resultado_servidor: null, actualizado_en: ahora,
  };
  let foto = null;
  if (fotoNueva) foto = { id: crypto.randomUUID(), inspeccion_id: insp.id, blob: fotoNueva, tomada_en: ahora, estado: 'pendiente' };
  try {
    await db.guardarInspeccion(insp, foto);
  } catch (e) { aviso('No se pudo guardar: ' + e.message, 5000); return; }
  aviso(navigator.onLine ? 'Guardado. Sincronizando…' : 'Guardado en la tablet. Se enviará al volver la red.');
  await inicio();
  sync.sincronizar('guardado');
}

async function diagnostico() {
  const filas = [];
  filas.push('Dispositivo: ' + (await db.leerConfig('dispositivo')));
  filas.push('Navegador: ' + navigator.userAgent);
  if (navigator.storage?.persisted) filas.push('Almacenamiento persistente: ' + ((await navigator.storage.persisted()) ? 'concedido' : 'no concedido'));
  if (navigator.storage?.estimate) { const e = await navigator.storage.estimate(); filas.push(`Uso: ${(e.usage / 1048576).toFixed(1)} MB de ${(e.quota / 1048576).toFixed(0)} MB`); }
  filas.push('App instalada: ' + (matchMedia('(display-mode: standalone)').matches || navigator.standalone ? 'sí' : 'no'));
  $('#diagInfo').innerHTML = filas.join('<br>');
  return filas;
}

$('#fIngreso').onsubmit = async (ev) => {
  ev.preventDefault();
  $('#errIngreso').textContent = '';
  try {
    await sync.ingresar(ev.target.usuario.value.trim(), ev.target.clave.value);
    if (navigator.storage?.persist) await navigator.storage.persist();
    await inicio();
  } catch (e) { $('#errIngreso').textContent = navigator.onLine ? e.message : 'Sin conexión: el primer ingreso necesita red.'; }
};
$('#btnNueva').onclick = () => abrirFormulario();
$('#btnCancelar').onclick = () => inicio();
$('#fInsp').addEventListener('input', recalcular);
$('#fInsp').addEventListener('submit', guardar);
$('#fInsp').foto.addEventListener('change', async (e) => {
  const a = e.target.files[0]; if (!a) return;
  fotoNueva = await comprimir(a);
  $('#vistaFoto').src = URL.createObjectURL(fotoNueva); $('#vistaFoto').hidden = false;
});
$('#btnSync').onclick = async () => {
  if (!navigator.onLine) { aviso('Sin conexión: los registros quedan guardados en la tablet.'); return; }
  const r = await sync.sincronizar('manual');
  if (r) aviso(r.errores.length ? 'Error: ' + r.errores[0] : `${r.confirmados} confirmados, ${r.fotos} fotos`);
};
$('#btnConciliar').onclick = async () => {
  try { $('#diag').textContent = JSON.stringify(await sync.conciliar(), null, 2); }
  catch (e) { $('#diag').textContent = e.message; }
};
$('#btnPersist').onclick = async () => { const r = await navigator.storage?.persist?.(); aviso('Persistencia: ' + (r ? 'concedida' : 'no concedida')); diagnostico(); };
$('#btnCopiarDiag').onclick = async () => {
  const txt = JSON.stringify({ info: await diagnostico(), historial: await db.leerConfig('historial_sync'),
    conciliacion: $('#diag').textContent }, null, 2);
  try { await navigator.clipboard.writeText(txt); aviso('Diagnóstico copiado'); } catch (e) { $('#diag').textContent = txt; }
};
$('#btnSalir').onclick = async () => {
  const p = (await db.porEstado('pendiente')).length;
  if (!confirm(p ? `Hay ${p} registros sin sincronizar que se perderán. ¿Continuar?` : '¿Cerrar sesión y borrar los datos locales?')) return;
  await db.borrarTodo(); location.reload();
};
document.querySelector('details').addEventListener('toggle', diagnostico);
sync.alCambiar(async (e) => {
  if (e.tipo === 'sesion') { aviso('La sesión expiró: ingrese de nuevo.'); mostrar('vIngreso'); }
  if (e.tipo === 'fin' && $('#vInicio').classList.contains('activa')) inicio(); else estado();
});
window.addEventListener('online', estado); window.addEventListener('offline', estado);

if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js');
(async () => {
  if (await db.leerConfig('token')) { await inicio(); sync.sincronizar('apertura'); }
  else { mostrar('vIngreso'); estado(); }
})();
window.frutika = { db, sync };
