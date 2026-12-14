// Reglas de calidad: misma lógica que calidad/reglas.py (el servidor recalcula y manda).
// Un valor igual al mínimo o al máximo es aceptado; una tolerancia igual al porcentaje es aceptada.
export const PARAMETROS = {
  temperatura_c: 'Temperatura', brix: 'Brix', firmeza: 'Firmeza',
  peso_fruto_g: 'Peso promedio del fruto', calibre_mm: 'Calibre', bloom_pct: 'Bloom',
};

// Límites de plausibilidad (igual que calidad/reglas.py): atrapan errores de digitación, no son rangos de calidad.
export const LIMITES = {
  temperatura_c: [-5, 45], brix: [0, 30], firmeza: [0, 1000], peso_fruto_g: [0.1, 10], calibre_mm: [5, 30], bloom_pct: [0, 100],
};
const MUESTRA_MAX = 100000;

const num = (v) => (v === null || v === undefined || v === '' ? null : Number(v));
const pct = (g, m) => Math.round((g * 10000) / m + 1e-9) / 100;
const f2 = (x) => (Math.round(x * 100 + 1e-9) / 100).toFixed(2);

/** Error de validación que indica qué campo del formulario lo causó (para marcarlo junto al campo). */
function errorDeCampo(mensaje, campo) {
  const e = new Error(mensaje); e.campo = campo; return e;
}

export function evaluar(valores, defectos, rangos, mercado) {
  const muestra = num(valores.muestra_g) ?? 1000;
  if (!(muestra > 0)) throw errorDeCampo('La muestra debe ser mayor que 0 g', 'muestra_g');
  if (muestra > MUESTRA_MAX) throw errorDeCampo(`La muestra no puede superar ${MUESTRA_MAX} g`, 'muestra_g');
  for (const [p, [mn, mx]] of Object.entries(LIMITES)) {
    const v = num(valores[p]);
    if (v !== null && !(v >= mn && v <= mx)) throw errorDeCampo(`${PARAMETROS[p]} ${v} fuera de lo posible (entre ${mn} y ${mx})`, p);
  }
  if (defectos.some(([, g]) => (num(g) || 0) < 0)) throw new Error('Los gramos de defecto no pueden ser negativos');
  let calidad = 0, condicion = 0;
  for (const [cat, g] of defectos) {
    const x = num(g) || 0;
    if (cat === 'calidad') calidad += x; else if (cat === 'condicion') condicion += x;
  }
  if (calidad + condicion > muestra) throw new Error('Los gramos con defecto superan la muestra');
  const calPct = pct(calidad, muestra), conPct = pct(condicion, muestra);
  const sinDano = Math.round((100 - calPct - conPct) * 100 + 1e-9) / 100;
  const alertas = [];
  for (const [p, nombre] of Object.entries(PARAMETROS)) {
    const v = num(valores[p]);
    if (v === null || !rangos || !rangos[p]) continue;
    const [mn, mx] = rangos[p].map(num);
    if (mn !== null && v < mn) alertas.push({ tipo: 'rango', parametro: p, mensaje: `${nombre} ${v} bajo el mínimo ${mn}` });
    else if (mx !== null && v > mx) alertas.push({ tipo: 'rango', parametro: p, mensaje: `${nombre} ${v} sobre el máximo ${mx}` });
  }
  const objetado = [];
  if (mercado) {
    if (calPct > num(mercado.tolerancia_calidad_pct)) objetado.push(`Defectos de calidad ${f2(calPct)} % sobre la tolerancia ${mercado.tolerancia_calidad_pct} %`);
    if (conPct > num(mercado.tolerancia_condicion_pct)) objetado.push(`Defectos de condición ${f2(conPct)} % sobre la tolerancia ${mercado.tolerancia_condicion_pct} %`);
    if (Math.round((calPct + conPct) * 100) / 100 > num(mercado.tolerancia_total_pct)) objetado.push(`Defectos totales ${f2(calPct + conPct)} % sobre la tolerancia ${mercado.tolerancia_total_pct} %`);
    const cmin = num(mercado.calibre_min_mm), cal = num(valores.calibre_mm);
    if (cmin !== null && cal !== null && cal < cmin) objetado.push(`Calibre ${cal} mm bajo el mínimo del mercado ${cmin} mm`);
  }
  for (const m of objetado) alertas.push({ tipo: 'mercado', mensaje: m });
  return {
    defectos_calidad_pct: calPct, defectos_condicion_pct: conPct, sin_dano_pct: sinDano,
    alertas, fuera_de_rango: alertas.length > 0, resultado: objetado.length ? 'OBJETADO' : 'APROBADO',
  };
}
