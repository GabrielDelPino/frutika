// KPI-05 en la tablet: los mismos casos de borde de pruebas/test_reglas.py contra pwa/app/reglas.js.
// Uso: node pruebas/js/reglas.test.mjs
import assert from 'node:assert/strict';
import { evaluar } from '../../pwa/app/reglas.js';

const RANGOS = { temperatura_c: ['0', '20'], brix: ['10', null], calibre_mm: ['10', null] };
const CHINA = { tolerancia_calidad_pct: '5', tolerancia_condicion_pct: '3', tolerancia_total_pct: '7', calibre_min_mm: '14' };
let n = 0;
const caso = (nombre, fn) => { fn(); n++; console.log('ok', nombre); };

for (const [p, v, alerta] of [['temperatura_c', 20, false], ['temperatura_c', 20.01, true], ['temperatura_c', 0, false], ['temperatura_c', -0.1, true],
  ['brix', 10, false], ['brix', 9.99, true], ['calibre_mm', 10, false], ['calibre_mm', 9.9, true], ['brix', null, false]]) {
  caso(`rango ${p}=${v}`, () => assert.equal(evaluar({ muestra_g: 1000, [p]: v }, [], RANGOS, null).alertas.some(a => a.parametro === p), alerta));
}
for (const [cal, con, res] of [[50, 0, 'APROBADO'], [51, 0, 'OBJETADO'], [0, 30, 'APROBADO'], [0, 31, 'OBJETADO'], [45, 26, 'OBJETADO'], [40, 30, 'APROBADO']]) {
  caso(`tolerancia ${cal}/${con}`, () => assert.equal(evaluar({ muestra_g: 1000, calibre_mm: 15 }, [['calidad', cal], ['condicion', con]], {}, CHINA).resultado, res));
}
caso('calibre mínimo', () => {
  assert.equal(evaluar({ muestra_g: 1000, calibre_mm: 14 }, [], {}, CHINA).resultado, 'APROBADO');
  assert.equal(evaluar({ muestra_g: 1000, calibre_mm: 13.99 }, [], {}, CHINA).resultado, 'OBJETADO');
});
caso('porcentajes del packing', () => {
  const r = evaluar({ muestra_g: 1000 }, [['calidad', 150], ['condicion', 62]], {}, null);
  assert.deepEqual([r.defectos_calidad_pct, r.defectos_condicion_pct, r.sin_dano_pct], [15, 6.2, 78.8]);
});
caso('muestra inválida', () => {
  assert.throws(() => evaluar({ muestra_g: 0 }, [], {}, null));
  assert.throws(() => evaluar({ muestra_g: 100 }, [['calidad', 80], ['condicion', 30]], {}, null));
});
console.log(`${n} casos aprobados`);
