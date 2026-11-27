"""Mide cada 5 s el uso de CPU y memoria de un grupo de control (cgroups v1) durante la prueba de carga.
Uso: python monitor_cgroup.py azure_web salida.json 300"""
import json
import sys
import time

g, salida, dur = sys.argv[1], sys.argv[2], float(sys.argv[3])
CG = '/sys/fs/cgroup'
leer = lambda p: open(f'{CG}/{p}').read().strip()
muestras, t0 = [], time.time()
u0 = int(leer(f'cpuacct/{g}/cpuacct.usage'))
while time.time() - t0 < dur:
    time.sleep(5)
    u1 = int(leer(f'cpuacct/{g}/cpuacct.usage'))
    muestras.append({'t': round(time.time() - t0, 1), 'cpu_pct': round((u1 - u0) / 5e9 * 100, 1),
                     'mem_mb': round(int(leer(f'memory/{g}/memory.usage_in_bytes')) / 2**20, 1)})
    u0 = u1
stat = dict(l.split() for l in leer(f'cpu/{g}/cpu.stat').splitlines())
json.dump({'grupo': g, 'cuota_cpu_us': int(leer(f'cpu/{g}/cpu.cfs_quota_us')),
           'limite_mem_mb': int(leer(f'memory/{g}/memory.limit_in_bytes')) // 2**20,
           'mem_max_mb': round(int(leer(f'memory/{g}/memory.max_usage_in_bytes')) / 2**20, 1),
           'cpu_stat': stat, 'muestras': muestras}, open(salida, 'w'), ensure_ascii=False, indent=1)
