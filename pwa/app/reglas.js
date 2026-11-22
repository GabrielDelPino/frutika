// Reglas de calidad: misma lógica que calidad/reglas.py (el servidor recalcula y manda).
// Un valor igual al mínimo o al máximo es aceptado; una tolerancia igual al porcentaje es aceptada.
export const PARAMETROS = {
  temperatura_c: 'Temperatura', brix: 'Brix', firmeza: 'Firmeza',
  peso_fruto_g: 'Peso promedio del fruto', calibre_mm: 'Calibre', bloom_pct: 'Bloom',
};

const num = (v) => (v === null || v === undefined || v === '' ? null : Number(v));
const pct = (g, m) => Math.round((g * 10000) / m + 1e-9) / 100;
const f2 = (x) => (Math.round(x * 100 + 1e-9) / 100).toFixed(2);

export function evaluar(valores, defectos, rangos, mercado) {
  const muestra = num(valores.muestra_g) ?? 1000;
  if (!(muestra > 0)) throw new Error('La muestra debe ser mayor que 0 g');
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
