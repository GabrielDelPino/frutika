"""Resume las corridas de Locust y el uso de recursos en un JSON (PR-12b).
Uso: python resumir_carga.py pruebas/evidencias/carga_azure az_rep1 az_rep2 ..."""
import csv
import json
import sys
from pathlib import Path

ev = Path(sys.argv[1])
res = {}
for n in sys.argv[2:]:
    filas = {r['Name']: r for r in csv.DictReader(open(ev / f'{n}_stats.csv', encoding='utf8'))}
    agg = filas.pop('Aggregated')
    p = lambda f, c: float(f[c]) if f and f[c] not in ('N/A', '') else None
    panel = {k: v for k, v in filas.items() if k.startswith('Panel') and k != 'Panel ingreso' and int(v['Request Count'])}
    peor = max(panel, key=lambda k: p(panel[k], '95%'))
    web = json.load(open(ev / f'{n}_recursos_web.json'))
    bd = json.load(open(ev / f'{n}_recursos_bd.json'))
    cpu = [m['cpu_pct'] for m in web['muestras']]
    res[n] = {
        'solicitudes': int(agg['Request Count']), 'fallas': int(agg['Failure Count']), 'rps': round(float(agg['Requests/s']), 2),
        'sync50_n': int(filas['API sync 50']['Request Count']), 'sync50_p50': p(filas['API sync 50'], '50%'),
        'sync50_p95': p(filas['API sync 50'], '95%'), 'reenvio_p95': p(filas.get('API sync reenvío 50'), '95%'),
        'panel_p95_max': p(panel[peor], '95%'), 'panel_p95_peor': peor,
        'panel_p95_todas': {k: p(v, '95%') for k, v in panel.items()},
        'web_cpu_prom': round(sum(cpu) / len(cpu)), 'web_cpu_max': max(cpu), 'web_mem_max_mb': web['mem_max_mb'],
        'bd_cpu_max': max(m['cpu_pct'] for m in bd['muestras']), 'bd_mem_max_mb': bd['mem_max_mb'],
        'bd_cuota_cpu_pct': bd['cuota_cpu_us'] // 1000, 'bd_periodos_limitados': int(bd['cpu_stat'].get('nr_throttled', 0)),
    }
json.dump(res, open(ev / 'resumen_carga_azure.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
