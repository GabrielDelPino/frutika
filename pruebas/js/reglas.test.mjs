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
for (const [p, v, ok] of [['temperatura_c', 45, true], ['temperatura_c', 45.1, false], ['temperatura_c', -5.1, false], ['brix', 30, true], ['brix', 140, false],
  ['bloom_pct', 100, true], ['bloom_pct', 150, false], ['calibre_mm', 4.9, false], ['peso_fruto_g', 0.05, false], ['firmeza', 5000, false]]) {
  caso(`límite ${p}=${v}`, () => {
    const f = () => evaluar({ muestra_g: 1000, [p]: v }, [], {}, null);
    if (ok) f(); else assert.throws(f, (e) => /fuera de lo posible/.test(e.message) && e.campo === p);   // indica qué campo marcar
  });
}
caso('muestra máxima y gramos negativos', () => {
  evaluar({ muestra_g: 100000 }, [], {}, null);
  assert.throws(() => evaluar({ muestra_g: 100001 }, [], {}, null));
  assert.throws(() => evaluar({ muestra_g: 1000 }, [['calidad', -50], ['condicion', 80]], {}, null), /negativos/);
});
caso('rango y mercado a la vez', () => {
  const r = evaluar({ muestra_g: 1000, brix: 9, calibre_mm: 13 }, [], RANGOS, CHINA);
  assert.equal(r.resultado, 'OBJETADO');
  assert.ok(r.alertas.some(a => a.tipo === 'rango') && r.alertas.filter(a => a.tipo === 'mercado').length === 1);
});
caso('solo alerta de rango no objeta', () => {
  const r = evaluar({ muestra_g: 1000, brix: 9, calibre_mm: 15 }, [], RANGOS, CHINA);
  assert.equal(r.resultado, 'APROBADO'); assert.ok(r.alertas.every(a => a.tipo === 'rango'));
});
caso('cuatro motivos de objeción juntos', () => {
  const r = evaluar({ muestra_g: 1000, calibre_mm: 13 }, [['calidad', 60], ['condicion', 40]], {}, CHINA);
  assert.equal(r.alertas.filter(a => a.tipo === 'mercado').length, 4);
});
caso('en el límite de cada tolerancia no objeta', () => {
  const r = evaluar({ muestra_g: 1000, calibre_mm: 14 }, [['calidad', 40], ['condicion', 30]], {}, CHINA);
  assert.equal(r.resultado, 'APROBADO'); assert.equal(r.alertas.length, 0);
});
console.log(`${n} casos aprobados`);
