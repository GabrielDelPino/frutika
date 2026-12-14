// Sugerencia de madurez por foto, en el dispositivo y sin conexión (spec 005).
// El modelo se ejecuta en un Web Worker con ONNX Runtime Web; aquí se prepara la foto, se decodifica la salida y se
// cuenta. La preparación y la decodificación siguen el paso 8 del cuaderno pruebas/vision/Frutika_deteccion_vision.ipynb,
// donde ese procedimiento coincidió en 100 % con Ultralytics. Las funciones puras se prueban en pruebas/js/vision.test.mjs.

export const CLASES = ['maduro', 'rojo', 'verde'];
const RUTA_FICHA = './modelo/frutika-det-v1.json';
let ficha = null, worker = null, cargando = null, sig = 0;
const espera = new Map();

/** Letterbox: escala para que la foto quepa en tam × tam manteniendo la proporción, centrada, igual que Ultralytics. */
export function letterbox(W, H, tam) {
  const r = Math.min(tam / W, tam / H);
  const nw = Math.round(W * r), nh = Math.round(H * r);
  return { r, nw, nh, dx: Math.round((tam - nw) / 2 - 0.1) || 0, dy: Math.round((tam - nh) / 2 - 0.1) || 0, W, H };  // || 0 evita -0
}

function iou(a, b) {
  const x0 = Math.max(a.x0, b.x0), y0 = Math.max(a.y0, b.y0), x1 = Math.min(a.x1, b.x1), y1 = Math.min(a.y1, b.y1);
  const inter = Math.max(0, x1 - x0) * Math.max(0, y1 - y0);
  return inter / ((a.x1 - a.x0) * (a.y1 - a.y0) + (b.x1 - b.x0) * (b.y1 - b.y0) - inter + 1e-9);
}

/** Decodifica la salida [1, 4 + clases, n] (cx, cy, w, h y un puntaje por clase), filtra por confianza, aplica NMS
 *  por clase y devuelve los recuadros en píxeles de la foto original. */
export function decodificar(salida, dims, caja, { conf, iouNms, maxDet }) {
  const nc = dims[1] - 4, n = dims[2];
  const cand = [];
  for (let i = 0; i < n; i++) {
    let mejor = 0, c = 0;
    for (let k = 0; k < nc; k++) { const s = salida[(4 + k) * n + i]; if (s > mejor) { mejor = s; c = k; } }
    if (mejor < conf) continue;
    const cx = salida[i], cy = salida[n + i], w = salida[2 * n + i], h = salida[3 * n + i];
    cand.push({ x0: cx - w / 2, y0: cy - h / 2, x1: cx + w / 2, y1: cy + h / 2, c, conf: mejor });
  }
  cand.sort((a, b) => b.conf - a.conf);
  const quedan = [];
  const porClase = Array.from({ length: nc }, () => []);
  for (const d of cand) {
    if (porClase[d.c].some(q => iou(q, d) >= iouNms)) continue;
    porClase[d.c].push(d); quedan.push(d);
    if (quedan.length >= maxDet) break;
  }
  const { r, dx, dy, W, H } = caja;
  const lim = (v, m) => Math.min(Math.max(v, 0), m);
  return quedan.map(d => ({
    x0: lim((d.x0 - dx) / r, W), y0: lim((d.y0 - dy) / r, H), x1: lim((d.x1 - dx) / r, W), y1: lim((d.y1 - dy) / r, H),
    clase: CLASES[d.c] ?? String(d.c), conf: d.conf,
  }));
}

/** Aplica la política «solo maduro»: un maduro bajo el umbral queda como «revisar» (RF-005-02). */
export function resumir(dets, umbral) {
  const conteos = { maduro: 0, rojo: 0, verde: 0, revisar: 0 };
  const marcadas = dets.map(d => {
    const final = d.clase === 'maduro' && d.conf < umbral ? 'revisar' : d.clase;
    conteos[final] = (conteos[final] || 0) + 1;
    return { ...d, final };
  });
  conteos.total = marcadas.length;
  return { conteos, dets: marcadas };
}

/** Gramos estimados de bayas rojas (C01) y verdes (C02): proporción de frutos por el peso de la muestra (DP-005-01). */
export function estimarGramos(conteos, muestraG) {
  if (!conteos.total || !(muestraG > 0)) return null;
  const g = (k) => Math.round((conteos[k] / conteos.total) * muestraG * 10) / 10;
  return { c01: g('rojo'), c02: g('verde') };
}

export async function cargarFicha() {
  if (!ficha) {
    const r = await fetch(RUTA_FICHA);
    if (!r.ok) throw new Error('No se encontró el modelo en el dispositivo');
    ficha = await r.json();
  }
  return ficha;
}

function obtenerWorker() {
  if (worker) return worker;
  worker = new Worker(new URL('./vision.worker.js', import.meta.url), { type: 'module' });
  worker.onmessage = ({ data }) => {
    const p = espera.get(data.id); if (!p) return;
    espera.delete(data.id);
    data.ok ? p.ok(data) : p.mal(new Error(data.error || 'Error del modelo'));
  };
  worker.onerror = (e) => {
    for (const p of espera.values()) p.mal(new Error(e.message || 'No se pudo iniciar el modelo'));
    espera.clear(); worker = null; cargando = null;
  };
  return worker;
}

function pedir(msj, transferir = []) {
  return new Promise((ok, mal) => {
    const id = ++sig; espera.set(id, { ok, mal });
    obtenerWorker().postMessage({ id, ...msj }, transferir);
  });
}

/** Carga el modelo en el worker (la primera vez tarda unos segundos). */
export async function preparar() {
  const f = await cargarFicha();
  if (!cargando) cargando = pedir({ tipo: 'cargar', modelo: new URL(`./modelo/${f.version}.onnx`, import.meta.url).href })
    .catch(e => { cargando = null; throw e; });
  return cargando;
}

async function tensorDesde(blob, tam) {
  const img = await createImageBitmap(blob, { imageOrientation: 'from-image' });
  const caja = letterbox(img.width, img.height, tam);
  const lienzo = typeof OffscreenCanvas !== 'undefined' ? new OffscreenCanvas(tam, tam)
    : Object.assign(document.createElement('canvas'), { width: tam, height: tam });
  const ctx = lienzo.getContext('2d', { willReadFrequently: true });
  ctx.fillStyle = 'rgb(114,114,114)'; ctx.fillRect(0, 0, tam, tam);
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = 'high';
  ctx.drawImage(img, caja.dx, caja.dy, caja.nw, caja.nh);
  img.close?.();
  const px = ctx.getImageData(0, 0, tam, tam).data, area = tam * tam;
  const datos = new Float32Array(3 * area);
  for (let i = 0; i < area; i++) {
    datos[i] = px[4 * i] / 255; datos[area + i] = px[4 * i + 1] / 255; datos[2 * area + i] = px[4 * i + 2] / 255;
  }
  return { datos, caja };
}

/** Sugerencia completa sobre una foto: devuelve recuadros, conteos, gramos estimados, versión, umbral y milisegundos. */
export async function sugerir(blob, muestraG) {
  const t0 = performance.now();
  const f = await cargarFicha();
  await preparar();
  const tam = f.entrada.forma[2];
  const { datos, caja } = await tensorDesde(blob, tam);
  const r = await pedir({ tipo: 'ejecutar', datos, tam }, [datos.buffer]);
  const umbral = f.umbral_app.umbral, piso = f.postproceso.conf_min;
  const dets = decodificar(r.salida, r.dims, caja, { conf: piso, iouNms: f.postproceso.iou_nms, maxDet: f.postproceso.max_det });
  const res = resumir(dets, umbral);
  return { ...res, gramos: estimarGramos(res.conteos, muestraG), version: f.version, piso, umbral,
    ms: Math.round(performance.now() - t0), msModelo: Math.round(r.ms), ancho: caja.W, alto: caja.H };
}
