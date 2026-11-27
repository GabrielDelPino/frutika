#!/bin/bash
# PR-12b: prueba de carga en el entorno con las capacidades de Azure (entorno_azure.sh debe estar iniciado).
# Escenarios: uso esperado (3 tablets y 10 usuarios del panel) 3 × 5 min; el mismo uso con la base al 20 % de un núcleo
# (B1ms sin créditos de CPU) 5 min; y estrés con 50 usuarios del panel 3 min.
set -e
RAIZ=$(cd "$(dirname "$0")/../.." && pwd); PY=${PY:-/opt/venv314/bin}; EV=$RAIZ/pruebas/evidencias/carga_azure
mkdir -p "$EV"; cd "$RAIZ"
corrida() {  # nombre usuarios panel segundos
  $PY/python pruebas/carga/monitor_cgroup.py azure_web "$EV/$1_recursos_web.json" $(( $4 + 20 )) &
  $PY/python pruebas/carga/monitor_cgroup.py azure_db "$EV/$1_recursos_bd.json" $(( $4 + 20 )) &
  PANEL=$3 $PY/locust -f pruebas/carga/locustfile.py --headless -u $2 -r 3 -t ${4}s --host http://127.0.0.1:8000 \
      --csv "$EV/$1" --html "$EV/$1.html" > "$EV/$1_resumen.txt" 2>&1 || true
  wait
}
echo 100000 > /sys/fs/cgroup/cpu/azure_db/cpu.cfs_quota_us
for i in 1 2 3; do corrida az_rep$i 13 10 300; done
echo 20000 > /sys/fs/cgroup/cpu/azure_db/cpu.cfs_quota_us
corrida az_bd20 13 10 300
echo 100000 > /sys/fs/cgroup/cpu/azure_db/cpu.cfs_quota_us
corrida az_estres50 53 50 180
echo listo > "$EV/terminado.txt"
