// Spec 005: decodificación, umbral y gramos de pwa/app/vision.js contra la salida real del modelo.
// El fixture lo genera fixtures/generar_vision.py con el mismo procedimiento del cuaderno (paso 8).
// Uso: node pruebas/js/vision.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { decodificar, estimarGramos, letterbox, resumir } from '../../pwa/app/vision.js';

const dir = new URL('./fixtures/', import.meta.url);
const ficha = JSON.parse(readFileSync(new URL('../../pwa/app/modelo/frutika-det-v1.json', import.meta.url)));
const esp = JSON.parse(readFileSync(new URL('vision_esperado.json', dir)));
const buf = readFileSync(new URL('vision_salida.bin', dir));
const salida = new Float32Array(buf.buffer, buf.byteOffset, buf.byteLength / 4);
let n = 0;
const caso = (nombre, fn) => { fn(); n++; console.log('ok', nombre); };
const P = { conf: ficha.postproceso.conf_min, iouNms: ficha.postproceso.iou_nms, maxDet: ficha.postproceso.max_det };

caso('letterbox igual al cuaderno', () => {
  const c = letterbox(esp.caja.W, esp.caja.H, 640);
  assert.equal(c.dx, esp.caja.dx); assert.equal(c.dy, esp.caja.dy); assert.ok(Math.abs(c.r - esp.caja.r) < 1e-9);
});

const dets = decodificar(salida, esp.dims, esp.caja, P);
caso(`mismas detecciones que Python (${esp.dets.length})`, () => {
  assert.equal(dets.length, esp.dets.length);
  dets.forEach((d, i) => {
    const e = esp.dets[i];
    assert.equal(d.clase, e.clase, `clase ${i}`);
    for (const k of ['x0', 'y0', 'x1', 'y1']) assert.ok(Math.abs(d[k] - e[k]) < 0.05, `${k} ${i}: ${d[k]} vs ${e[k]}`);
    assert.ok(Math.abs(d.conf - e.conf) < 1e-5, `conf ${i}`);
  });
});

caso('piso de confianza: nada bajo 0,25 (RF-005-03)', () => assert.ok(dets.every(d => d.conf >= P.conf)));

caso('maduro bajo el umbral pasa a revisar y no suma (RF-005-02)', () => {
  const U = ficha.umbral_app.umbral;
  const { conteos, dets: m } = resumir(dets, U);
  const bajo = dets.filter(d => d.clase === 'maduro' && d.conf < U).length;
  assert.equal(conteos.revisar, bajo);
  assert.equal(conteos.maduro, dets.filter(d => d.clase === 'maduro').length - bajo);
  assert.equal(conteos.total, dets.length);
  assert.ok(m.filter(d => d.final === 'revisar').every(d => d.clase === 'maduro' && d.conf < U));
  assert.ok(m.filter(d => d.clase !== 'maduro').every(d => d.final === d.clase), 'rojo y verde se aceptan');
});

caso('umbral de la app = 0,725 (DP-005-02)', () => assert.equal(ficha.umbral_app.umbral, 0.725));

caso('gramos estimados por proporción de frutos (DP-005-01)', () => {
  assert.deepEqual(estimarGramos({ maduro: 50, rojo: 10, verde: 5, revisar: 15, total: 80 }, 1000), { c01: 125, c02: 62.5 });
  assert.deepEqual(estimarGramos({ maduro: 1, rojo: 1, verde: 1, revisar: 0, total: 3 }, 1000), { c01: 333.3, c02: 333.3 });
  assert.equal(estimarGramos({ total: 0 }, 1000), null);
  assert.equal(estimarGramos({ maduro: 1, rojo: 0, verde: 0, revisar: 0, total: 1 }, 0), null);
});

caso('NMS por clase: dos cajas casi iguales de distinta clase se conservan', () => {
  const nn = 2, s = new Float32Array(7 * nn);
  const put = (i, cx, cy, w, h, sc) => { s[i] = cx; s[nn + i] = cy; s[2 * nn + i] = w; s[3 * nn + i] = h; sc.forEach((v, k) => (s[(4 + k) * nn + i] = v)); };
  put(0, 100, 100, 20, 20, [0.9, 0, 0]); put(1, 101, 100, 20, 20, [0, 0.8, 0]);
  const caja = { r: 1, dx: 0, dy: 0, W: 640, H: 640 };
  assert.equal(decodificar(s, [1, 7, nn], caja, P).length, 2);
  put(1, 101, 100, 20, 20, [0.8, 0, 0]);
  assert.equal(decodificar(s, [1, 7, nn], caja, P).length, 1, 'misma clase se suprime');
});

console.log(`${n} casos aprobados`);
