// Interfaz de la aplicación de terreno. Todo se guarda primero en la tablet; la red solo se usa para sincronizar.
import * as db from './db.js';
import * as sync from './sync.js';
import { evaluar, PARAMETROS } from './reglas.js';
import * as vision from './vision.js';

const $ = (s) => document.querySelector(s);
const CAMPOS = ['mercado_id', 'muestra_g', 'temperatura_c', 'brix', 'firmeza', 'peso_fruto_g', 'calibre_mm', 'bloom_pct', 'observaciones'];
let catalogo = null, editando = null, fotoNueva = null, mercadoSag;   // mercadoSag: destino cuyo resumen del SAG ya se dibujó
let fotoOriginal = null, fotoGuardada = null, sugerencia = null;      // spec 005: foto para la sugerencia y sugerencia vigente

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
  const p = (await db.porEstado('pendiente')).length + (await db.recepcionesPorEstado('pendiente')).length;
  const r = (await db.porEstado('rechazado')).length + (await db.recepcionesPorEstado('rechazado')).length;
  $('#estadoCola').textContent = `${p} pendiente${p === 1 ? '' : 's'}` + (r ? ` · ${r} rechazado${r === 1 ? '' : 's'}` : '');
  $('#estadoCola').className = 'chip ' + (r ? 'rech' : p ? 'pend' : 'cero');
}

async function inicio() {
  catalogo = await db.leerConfig('catalogo');
  const u = await db.leerConfig('usuario');
  $('#hdrUsuario').textContent = u ? `${u.usuario} · ${u.cliente}` : '';
  if (u?.rol === 'recepcionista') return inicioRecepcion();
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

// ---- Recepción de lotes (rol Recepcionista): paso 1 del flujo. Se guarda en la tablet y se sincroniza después. ----
async function inicioRecepcion() {
  catalogo = await db.leerConfig('catalogo');
  const f = $('#fRecep');
  const elegida = f.r_variedad_id.value;   // una sincronización que termina mientras se escribe no debe borrar lo elegido
  opciones(f.r_variedad_id, catalogo?.variedades || [], v => v.nombre);
  f.r_variedad_id.value = elegida;
  const hist = (await db.leerConfig('historial_sync')) || [];
  $('#ultimaSyncRecep').textContent = hist.length
    ? `Última sincronización: ${fecha(hist[0].fin)} · ${hist[0].confirmados} confirmadas` + (hist[0].errores.length ? ` · ${hist[0].errores[0]}` : '')
    : 'Aún no se ha sincronizado.';
  const nombreVar = Object.fromEntries((catalogo?.variedades || []).map(v => [v.id, v.nombre]));
  const regs = await db.recepciones();
  const locales = await db.inspecciones();
  const delCatalogo = Object.fromEntries((catalogo?.lotes || []).map(l => [l.codigo, l]));
  const etiquetaLote = (r) => {
    const l = delCatalogo[r.codigo];
    return l ? `<span class="lote-estado ${estadoDelLote(l, locales)}">${TEXTO_ESTADO[estadoDelLote(l, locales)]}</span>` : '';
  };
  $('#listaRecep').innerHTML = regs.length ? regs.map(r => `
    <div class="item">
      <div><b>${r.codigo}</b> · ${nombreVar[r.variedad_id] || ''} ${etiquetaLote(r)}
        <small>${fecha(r.recibida_en)} · ${r.peso_kg} kg · ${r.bins} bins${r.cuartel ? ' · cuartel ' + r.cuartel : ''}${r.motivo ? ` · <span class="error">${r.motivo}</span>` : ''}</small></div>
      <span class="estado ${r.estado}">${r.estado}</span>
    </div>`).join('') : '<p class="nota">No hay recepciones. Registre la primera arriba.</p>';
  await estado();
  mostrar('vRecepcion');
}

async function guardarRecepcion(ev) {
  ev.preventDefault();
  const f = $('#fRecep');
  if (!f.reportValidity()) return;
  if (!(aNumero(f.r_peso_kg.value) > 0)) { aviso('El peso del lote debe ser mayor que 0.', 4000); return; }
  const ahora = new Date().toISOString();
  const rec = {
    id: crypto.randomUUID(), recibida_en: ahora, rev: 1, estado: 'pendiente', motivo: '',
    codigo: f.r_codigo.value.trim().toUpperCase(), variedad_id: f.r_variedad_id.value, productor: f.r_productor.value.trim(),
    csg: f.r_csg.value.trim(), guia_despacho: f.r_guia_despacho.value.trim(), cuartel: f.r_cuartel.value.trim(),
    peso_kg: String(aNumero(f.r_peso_kg.value)), bins: f.r_bins.value,
  };
  try { await db.guardarRecepcion(rec); } catch (e) { aviso('No se pudo guardar: ' + e.message, 5000); return; }
  f.reset();
  aviso(navigator.onLine ? 'Recepción guardada. Sincronizando…' : 'Guardada en la tablet. Se enviará al volver la red.');
  await inicioRecepcion();
  sync.sincronizar('guardado');
}

function opciones(sel, items, texto) {
  sel.innerHTML = '<option value="">Seleccione…</option>' + items.map(i => `<option value="${i.id}">${texto(i)}</option>`).join('');
}

async function abrirFormulario(id = null) {
  catalogo = await db.leerConfig('catalogo');
  if (!catalogo) { aviso('Falta el catálogo: conéctese una vez para descargarlo.'); return; }
  const f = $('#fInsp'); f.reset(); fotoNueva = null; $('#vistaFoto').hidden = true; mercadoSag = undefined;
  fotoOriginal = null; fotoGuardada = null; sugerencia = null; descartarSugerencia('');   // formulario nuevo: no hay nada que deshacer
  opciones(f.variedad_id, catalogo.variedades, v => v.nombre);
  opciones(f.mercado_id, catalogo.mercados, m => `${m.nombre} (inspección ${m.inspeccion_sag === 'usda' ? 'USDA' : 'origen'})`);
  for (const cat of ['calidad', 'condicion']) {
    $(cat === 'calidad' ? '#defCalidad' : '#defCondicion').innerHTML = catalogo.defectos.filter(d => d.categoria === cat)
      .map(d => `<label>${d.codigo} ${d.nombre}<input type="text" pattern="([0-9]+([.,][0-9]*)?|[.,][0-9]+)" autocomplete="off" inputmode="decimal" data-defecto="${d.id}"></label>`).join('');
  }
  await prepararLoteRecibido(f);
  editando = id ? await db.inspeccion(id) : null;
  if (editando) {
    const e = editando;
    f.lote_codigo.value = e.lote.codigo; f.variedad_id.value = e.lote.variedad_id; f.productor.value = e.lote.productor || '';
    f.csg.value = e.lote.csg || ''; f.guia_despacho.value = e.lote.guia_despacho || '';
    for (const c of CAMPOS) if (f[c]) f[c].value = e.valores[c] ?? '';
    for (const d of e.defectos) { const inp = f.querySelector(`[data-defecto="${d.tipo_defecto_id}"]`); if (inp) inp.value = d.gramos; }
    $('#lblRecibido').hidden = true;   // al editar una inspección ya hecha no se cambia de lote
    const sincronizado = e.estado === 'sincronizado';
    ['lote_codigo', 'variedad_id', 'productor', 'csg', 'guia_despacho'].forEach(n => (f[n].disabled = sincronizado));
    const fotos = await db.fotosDe(e.id);
    if (fotos.length) { fotoGuardada = fotos[0].blob; $('#vistaFoto').src = URL.createObjectURL(fotos[0].blob); $('#vistaFoto').hidden = false; }
  } else {
    ['lote_codigo', 'variedad_id', 'productor', 'csg', 'guia_despacho'].forEach(n => (f[n].disabled = false));
  }
  $('#vision').hidden = !fotoGuardada;
  recalcular();
  mostrar('vForm');
}

/** Lotes que el recepcionista ya registró: el operario elige uno y no digita guía, productor ni variedad. */
const TEXTO_ESTADO = { recibido: 'pendiente de inspección', inspeccionado: 'inspeccionado', revisado: 'con corrección del supervisor' };

/** Estado del lote: el que trajo el catálogo, subido a «inspeccionado» si en esta tablet ya hay una inspección suya sin sincronizar. */
function estadoDelLote(l, locales) {
  if (l.estado === 'recibido' && locales.some(i => i.lote?.codigo === l.codigo)) return 'inspeccionado';
  return l.estado || 'recibido';
}

async function prepararLoteRecibido(f) {
  const lotes = catalogo.lotes || [];
  const locales = await db.inspecciones();
  $('#lblRecibido').hidden = !lotes.length;
  $('#infoRecibido').textContent = '';
  f.lote_recibido.innerHTML = '<option value="">Otro lote (digitar a mano)…</option>' + lotes.map(l => `<option value="${l.codigo}">${l.codigo} · ${l.productor || 'sin productor'} · ${TEXTO_ESTADO[estadoDelLote(l, locales)]}</option>`).join('');
  const datosLote = ['lote_codigo', 'variedad_id', 'productor', 'csg', 'guia_despacho'];
  f.lote_recibido.onchange = () => {
    const l = lotes.find(x => x.codigo === f.lote_recibido.value);
    datosLote.forEach(n => (f[n].disabled = !!l));   // un lote ya recibido se muestra, no se digita de nuevo
    if (!l) { $('#infoRecibido').textContent = ''; return; }
    f.lote_codigo.value = l.codigo; f.variedad_id.value = l.variedad_id; f.productor.value = l.productor || '';
    f.csg.value = l.csg || ''; f.guia_despacho.value = l.guia_despacho || '';
    $('#infoRecibido').textContent = `Recibido: ${l.peso_kg ?? '—'} kg · ${l.bins ?? '—'} bins` + (l.cuartel ? ` · cuartel ${l.cuartel}` : '');
    recalcular();
  };
}

// ---- Sugerencia de madurez por foto (spec 005). La IA sugiere; la persona confirma o corrige. ----
const NOMBRES_V = { maduro: 'Maduros', rojo: 'Rojos', verde: 'Verdes', revisar: 'Revisar' };
/** Acepta coma o punto como separador decimal (el teclado chileno escribe coma). */
const aNumero = (v) => Number(String(v).trim().replace(',', '.'));
const num = (n) => Number(n).toLocaleString('es-CL', { maximumFractionDigits: 1 });
const COLORES_V = { maduro: '#2b3f7a', rojo: '#b3261e', verde: '#17652f', revisar: '#c98a00' };

function idsDefectosVision() {
  const d = catalogo?.defectos || [];
  const buscar = (cod, re) => (d.find(x => x.codigo === cod) || d.find(x => re.test(x.nombre)))?.id;
  return { c01: buscar('C01', /bayas rojas/i), c02: buscar('C02', /bayas verdes/i) };
}

/** Si la persona usó la sugerencia, devuelve C01 y C02 a lo que tenían antes de usarla (no deja valores de otra foto). */
function deshacerSugerenciaUsada() {
  if (!sugerencia?.usada || !sugerencia.previos) return false;
  const ids = idsDefectosVision(), f = $('#fInsp');
  for (const [clave, id] of [['c01', ids.c01], ['c02', ids.c02]]) {
    const inp = id && f.querySelector(`[data-defecto="${id}"]`);
    if (inp) inp.value = sugerencia.previos[clave];
  }
  sugerencia.usada = false;
  recalcular();
  return true;
}

function descartarSugerencia(texto) {
  const revertida = deshacerSugerenciaUsada();
  sugerencia = null;
  $('#visionRes').hidden = true;
  $('#visionEstado').textContent = texto || (revertida ? 'Se quitaron los valores sugeridos de la foto anterior.' : '');
  $('#visionEstado').classList.remove('error');
  if ($('#vistaFoto').src) $('#vistaFoto').hidden = !(fotoNueva || fotoGuardada);
}

function dibujarSugerencia(res, img) {
  const lienzo = $('#visionLienzo'), ctx = lienzo.getContext('2d');
  const escala = Math.min(1, 1100 / Math.max(img.width, img.height));
  lienzo.width = Math.round(img.width * escala); lienzo.height = Math.round(img.height * escala);
  ctx.drawImage(img, 0, 0, lienzo.width, lienzo.height);
  const k = lienzo.width / res.ancho, g = Math.max(2, Math.round(lienzo.width / 360));
  for (const d of res.dets) {
    ctx.strokeStyle = COLORES_V[d.final] || '#fff'; ctx.lineWidth = g;
    ctx.setLineDash(d.final === 'revisar' ? [3 * g, 2 * g] : []);
    ctx.strokeRect(d.x0 * k, d.y0 * k, (d.x1 - d.x0) * k, (d.y1 - d.y0) * k);
  }
  ctx.setLineDash([]);
  const c = res.conteos, pct = (n) => c.total ? Math.round((n / c.total) * 100) : 0;
  const lista = $('#visionConteo'); lista.replaceChildren();
  for (const clave of ['maduro', 'rojo', 'verde', 'revisar']) {
    const li = document.createElement('li'); li.className = clave;
    li.append(`${NOMBRES_V[clave]} `); const b = document.createElement('b'); b.textContent = c[clave]; li.append(b, ` (${pct(c[clave])} %)`);
    lista.append(li);
  }
  lienzo.setAttribute('aria-label', `Foto de la muestra con ${c.total} frutos marcados: ${c.maduro} maduros, ${c.rojo} rojos, ${c.verde} verdes y ${c.revisar} por revisar.`);
  const ids = idsDefectosVision(), muestra = aNumero($('#fInsp').muestra_g.value) || 0;
  $('#visionGramos').textContent = res.gramos
    ? `Estimado para la muestra de ${num(muestra)} g: bayas rojas ${num(res.gramos.c01)} g y bayas verdes ${num(res.gramos.c02)} g (por proporción de frutos).`
    : 'Indique el peso de la muestra para estimar los gramos.';
  $('#btnUsarSug').disabled = !res.gramos || !ids.c01 || !ids.c02;
  $('#vistaFoto').hidden = true;
  $('#visionRes').hidden = false;
}

async function pedirSugerencia() {
  const foto = fotoOriginal || fotoNueva || fotoGuardada;
  if (!foto) return;
  const boton = $('#btnSugerir'), est = $('#visionEstado');
  boton.disabled = true; est.classList.remove('error');
  est.textContent = 'Analizando la foto en este dispositivo…';
  const esta = foto;
  try {
    const res = await vision.sugerir(foto, aNumero($('#fInsp').muestra_g.value) || 0);
    if ((fotoOriginal || fotoNueva || fotoGuardada) !== esta) return;   // la foto cambió mientras se analizaba (RF-005-11)
    if (!res.conteos.total) { descartarSugerencia('No se reconocieron arándanos en la foto; registre los valores a mano.'); return; }
    deshacerSugerenciaUsada();
    sugerencia = { res, usada: false, previos: null, creada_en: new Date().toISOString() };
    const img = await createImageBitmap(foto, { imageOrientation: 'from-image' });
    dibujarSugerencia(res, img); img.close?.();
    est.textContent = `Listo en ${(res.ms / 1000).toFixed(1).replace('.', ',')} s (modelo ${res.msModelo} ms).`;
  } catch (e) {
    console.error('sugerencia', e);
    descartarSugerencia('No se pudo usar la sugerencia en este dispositivo. Registre los valores a mano.');   // RF-005-08
    est.classList.add('error');
  } finally { boton.disabled = false; }
}

function usarSugerencia() {
  if (!sugerencia?.res.gramos) return;
  const ids = idsDefectosVision(), f = $('#fInsp');
  const i01 = f.querySelector(`[data-defecto="${ids.c01}"]`), i02 = f.querySelector(`[data-defecto="${ids.c02}"]`);
  if (!sugerencia.usada) sugerencia.previos = { c01: i01.value, c02: i02.value };   // para poder deshacer al ignorar o cambiar la foto
  i01.value = sugerencia.res.gramos.c01;
  i02.value = sugerencia.res.gramos.c02;
  sugerencia.usada = true;
  recalcular();
  $('#visionEstado').textContent = 'Valores sugeridos cargados en bayas rojas y verdes. Puede corregirlos antes de guardar.';
}

function ignorarSugerencia() {
  if (!sugerencia) return;
  const revertida = deshacerSugerenciaUsada();
  sugerencia.usada = false;
  $('#visionEstado').textContent = revertida
    ? 'Sugerencia ignorada: se restauraron los valores anteriores. Registre los valores a mano.'
    : 'Sugerencia ignorada: registre los valores a mano.';
}

/** Registro de auditoría de la sugerencia que viaja con la inspección (RF-005-05). */
function registroSugerencia(defectos) {
  const ids = idsDefectosVision();
  const fin = (id) => Number(defectos.find(d => d.tipo_defecto_id === id)?.gramos || 0);
  const c01 = fin(ids.c01), c02 = fin(ids.c02);
  const igual = (a, b) => Math.abs(a - b) < 0.05;
  if (!sugerencia) {
    const prev = editando?.sugerencia_vision;
    if (!prev) return null;
    const decision = prev.decision === 'ignorada' ? 'ignorada'
      : (igual(c01, prev.c01_sugerido_g ?? 0) && igual(c02, prev.c02_sugerido_g ?? 0) ? 'aceptada' : 'corregida');
    return { ...prev, c01_final_g: c01, c02_final_g: c02, decision };
  }
  const r = sugerencia.res, g = r.gramos;
  const decision = !sugerencia.usada ? 'ignorada' : (g && igual(c01, g.c01) && igual(c02, g.c02) ? 'aceptada' : 'corregida');
  return { version_modelo: r.version, piso: r.piso, umbral: r.umbral, n_maduro: r.conteos.maduro, n_rojo: r.conteos.rojo,
    n_verde: r.conteos.verde, n_revisar: r.conteos.revisar, c01_sugerido_g: g ? g.c01 : null, c02_sugerido_g: g ? g.c02 : null,
    c01_final_g: c01, c02_final_g: c02, decision, ms: r.ms, creada_en: sugerencia.creada_en };
}

function leerFormulario() {
  const f = $('#fInsp');
  const valores = {};
  for (const c of CAMPOS) valores[c] = f[c].value === '' ? null : (c === 'mercado_id' || c === 'observaciones' ? f[c].value : aNumero(f[c].value));
  if (valores.observaciones === null) valores.observaciones = '';
  const defectos = [...f.querySelectorAll('[data-defecto]')].filter(i => i.value !== '' && aNumero(i.value) > 0)
    .map(i => ({ tipo_defecto_id: i.dataset.defecto, gramos: aNumero(i.value) }));
  const lote = { codigo: f.lote_codigo.value.trim().toUpperCase(), variedad_id: f.variedad_id.value,
    productor: f.productor.value.trim(), csg: f.csg.value.trim(), guia_despacho: f.guia_despacho.value.trim() };
  return { valores, defectos, lote };
}

// Resumen del SAG del destino (RF-004-08). Viene en el catálogo, así que funciona sin red. Se dibuja solo al cambiar de
// destino para no cerrar el desplegable mientras se llenan los datos. Los textos entran por textContent, no por HTML.
function mostrarRequisitosSag(mercado) {
  const id = mercado ? mercado.id : null;
  if (id === mercadoSag) return;
  mercadoSag = id;
  const cont = $('#reqSag'), r = mercado && mercado.requisitos_sag;
  cont.replaceChildren();
  cont.hidden = !r;
  if (!r) return;
  const det = document.createElement('details'), sum = document.createElement('summary');
  sum.textContent = `Requisitos del SAG para ${r.pais} (arándano fresco)`;
  det.append(sum);
  for (const b of r.bloques) {
    const h = document.createElement('h3'), t = document.createElement('p');
    h.textContent = b.titulo; t.textContent = b.texto; det.append(h, t);
  }
  const pie = document.createElement('p'), aviso = document.createElement('p');
  pie.className = 'nota'; aviso.className = 'nota';
  pie.textContent = `Fuente: ${r.fuente}. Consultado el ${r.fecha_consulta.split('-').reverse().join('-')}.`;
  aviso.textContent = r.aviso;
  det.append(pie, aviso); cont.append(det);
}

/** Lista de mensajes con su título. Los motivos del objetado (tolerancias del destino) van aparte de las alertas de rango. */
function bloqueAlertas(titulo, lista, vacio = '') {
  if (!lista.length) return vacio ? `<div class="alertas"><b>${titulo}</b><span class="ok">${vacio}</span></div>` : '';
  return `<div class="alertas"><b>${titulo}</b>${lista.map(a => `<div class="${a.tipo}">${a.mensaje}</div>`).join('')}</div>`;
}

function recalcular() {
  const f = $('#fInsp');
  const { valores, defectos, lote } = leerFormulario();
  const cat = Object.fromEntries(catalogo.defectos.map(d => [d.id, d.categoria]));
  const mercado = catalogo.mercados.find(m => m.id === valores.mercado_id) || null;
  $('#infoMercado').textContent = mercado ? `Tolerancias: calidad ${mercado.tolerancia_calidad_pct} %, condición ${mercado.tolerancia_condicion_pct} %, total ${mercado.tolerancia_total_pct} %${mercado.calibre_min_mm ? `, calibre mínimo ${mercado.calibre_min_mm} mm` : ''}.` : '';
  mostrarRequisitosSag(mercado);
  f.querySelectorAll('.error-campo').forEach(x => x.remove());
  try {
    const r = evaluar(valores, defectos.map(d => [cat[d.tipo_defecto_id], d.gramos]), catalogo.rangos[lote.variedad_id] || {}, mercado);
    Object.keys(PARAMETROS).forEach(p => f[p].classList.toggle('fuera', r.alertas.some(a => a.parametro === p)));
    // Sin datos de la muestra no se muestra un 100 % "sin daño" que parezca un resultado: queda pendiente.
    const sinDatos = !defectos.length && !Object.keys(PARAMETROS).some(p => valores[p] !== null);
    if (sinDatos) {
      $('#resumen').innerHTML = `<div class="resultado PENDIENTE">Evaluación pendiente</div><p class="nota">Ingrese los datos de la muestra y los defectos para ver el resultado.</p>`;
      return r;
    }
    $('#resumen').innerHTML = `<div class="pcts"><div><b>${r.sin_dano_pct.toFixed(1)} %</b>Sin daño</div><div><b>${r.defectos_calidad_pct.toFixed(1)} %</b>Calidad</div><div><b>${r.defectos_condicion_pct.toFixed(1)} %</b>Condición</div></div>
      <div class="resultado ${r.resultado}">${mercado ? r.resultado : 'Seleccione el destino'}</div>
      ${bloqueAlertas('Motivos del objetado', r.alertas.filter(a => a.tipo === 'mercado'))}
      ${bloqueAlertas('Alertas de rango', r.alertas.filter(a => a.tipo !== 'mercado'), 'Sin alertas de rango')}`;
    return r;
  } catch (e) {
    // El error se muestra también junto al campo que lo causó: en un formulario largo el resumen queda fuera de la vista.
    f.querySelectorAll('.error-campo').forEach(x => x.remove());
    ['muestra_g', ...Object.keys(PARAMETROS)].forEach(p => f[p].classList.remove('fuera'));
    if (e.campo && f[e.campo]) {
      f[e.campo].classList.add('fuera');
      const aviso = document.createElement('small'); aviso.className = 'error-campo'; aviso.setAttribute('role', 'alert');
      aviso.textContent = e.message; f[e.campo].closest('label').append(aviso);
    }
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
  if (!r) { aviso('Revise los datos: ' + $('#resumen').textContent.trim(), 4500); return; }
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
    sugerencia_vision: registroSugerencia(defectos),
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
$('#fRecep').addEventListener('submit', guardarRecepcion);
$('#btnSyncRecep').onclick = async () => {
  if (!navigator.onLine) { aviso('Sin conexión: las recepciones quedan guardadas en la tablet.'); return; }
  const r = await sync.sincronizar('manual');
  if (r) aviso(r.errores.length ? 'Error: ' + r.errores[0] : `${r.confirmados} confirmadas`);
};
$('#btnSalirRecep').onclick = async () => {
  const p = (await db.recepcionesPorEstado('pendiente')).length;
  if (!confirm(p ? `Hay ${p} recepciones sin sincronizar que se perderán. ¿Continuar?` : '¿Cerrar sesión y borrar los datos locales?')) return;
  await db.borrarTodo(); location.reload();
};
$('#btnCancelar').onclick = () => inicio();
$('#fInsp').addEventListener('input', recalcular);
$('#fInsp').addEventListener('submit', guardar);
$('#fInsp').foto.addEventListener('change', async (e) => {
  const a = e.target.files[0]; if (!a) return;
  fotoOriginal = a;
  descartarSugerencia('');                                   // una foto nueva invalida la sugerencia anterior (RF-005-11)
  fotoNueva = await comprimir(a);
  $('#vistaFoto').src = URL.createObjectURL(fotoNueva); $('#vistaFoto').hidden = false;
  $('#vision').hidden = false;
  vision.preparar().catch(() => {});                         // carga el modelo en segundo plano para responder antes
});
$('#btnSugerir').onclick = pedirSugerencia;
$('#btnUsarSug').onclick = usarSugerencia;
$('#btnIgnorarSug').onclick = ignorarSugerencia;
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
  if (e.tipo === 'fin' && ($('#vInicio').classList.contains('activa') || $('#vRecepcion').classList.contains('activa'))) inicio(); else estado();
});
window.addEventListener('online', estado); window.addEventListener('offline', estado);

if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js');
(async () => {
  if (await db.leerConfig('token')) { await inicio(); sync.sincronizar('apertura'); }
  else { mostrar('vIngreso'); estado(); }
})();
window.frutika = { db, sync };
