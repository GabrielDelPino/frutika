#!/bin/bash
# Entorno de preproducción con las capacidades del destino cotizado en Azure (PR-12b, 27-11-2026).
# Máquina virtual Linux (Ubuntu 24.04, cgroups v1). Reproduce:
#   App Service Basic B1, Linux  -> 1 núcleo y 1,75 GB para Gunicorn (Python 3.14, 2 procesos × 4 hilos, como entrypoint.sh)
#   PostgreSQL Flexible B1ms     -> 1 vCore y 2 GiB para PostgreSQL 18.6 con pgvector; 240 IOPS de disco (64 GiB, Premium SSD)
#   Red Internet hasta Chile Central -> 15 ms de retardo en cada sentido (30 ms ida y vuelta) entre los usuarios y la API,
#                                       con proxy_latencia.py (el núcleo no trae el módulo netem de tc)
# Uso: sudo pruebas/carga/entorno_azure.sh iniciar [cpu_bd_pct]   (cpu_bd_pct=20 simula B1ms sin créditos de CPU)
#      sudo pruebas/carga/entorno_azure.sh detener
set -e
PG=${PG:-/opt/pg18/bin}; DATOS=${DATOS:-/opt/pgdata18}; PY=${PY:-/opt/venv314/bin}
RAIZ=$(cd "$(dirname "$0")/../.." && pwd); CG=/sys/fs/cgroup; DISCO=${DISCO:-254:0}
PUERTO_BD=5433; RETARDO_MS=${RETARDO_MS:-15}

grupo() {  # grupo nombre cpu_pct memoria_bytes
  for c in cpu cpuacct memory blkio; do mkdir -p $CG/$c/$1; done
  echo 100000 > $CG/cpu/$1/cpu.cfs_period_us
  echo $(( $2 * 1000 )) > $CG/cpu/$1/cpu.cfs_quota_us
  echo $3 > $CG/memory/$1/memory.limit_in_bytes
}
en_grupo() { local g=$1; shift; sh -c "for c in cpu cpuacct memory blkio; do echo \$\$ > $CG/\$c/$g/cgroup.procs; done; exec \"\$@\"" _ "$@"; }

iniciar() {
  local cpu_bd=${1:-100}
  grupo azure_db "$cpu_bd" $((2 * 1024 * 1024 * 1024))
  grupo azure_web 100 $((1792 * 1024 * 1024))
  echo "$DISCO 240" > $CG/blkio/azure_db/blkio.throttle.read_iops_device
  echo "$DISCO 240" > $CG/blkio/azure_db/blkio.throttle.write_iops_device
  # Base de datos
  en_grupo azure_db su postgres -c "$PG/pg_ctl -D $DATOS -l /tmp/pg18.log -o '-p $PUERTO_BD -c shared_buffers=512MB -c max_connections=50 -c listen_addresses=127.0.0.1' start -w"
  # Aplicación
  cd "$RAIZ"
  export DB_PORT=$PUERTO_BD DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
  en_grupo azure_web $PY/gunicorn frutika.wsgi:application --bind 127.0.0.1:8001 --workers 2 --worker-class gthread \
      --threads 4 --timeout 60 --daemon --pid /tmp/gunicorn_azure.pid --error-logfile /tmp/gunicorn_azure.log
  # Retardo de red solo entre los usuarios y la API (puerto 8000 -> 8001), no entre la aplicación y la base,
  # que en Azure van por la red virtual. El proxy corre fuera de los grupos: representa a Internet.
  nohup $PY/python "$RAIZ/pruebas/carga/proxy_latencia.py" 8000 127.0.0.1:8001 $RETARDO_MS >/tmp/proxy.log 2>&1 &
  echo $! > /tmp/proxy_azure.pid
  sleep 3; echo "Entorno iniciado: BD ${cpu_bd} % de 1 núcleo, web 1 núcleo, retardo ${RETARDO_MS} ms por sentido"
}

detener() {
  [ -f /tmp/gunicorn_azure.pid ] && kill "$(cat /tmp/gunicorn_azure.pid)" 2>/dev/null || true
  su postgres -c "$PG/pg_ctl -D $DATOS stop -m fast" 2>/dev/null || true
  [ -f /tmp/proxy_azure.pid ] && kill "$(cat /tmp/proxy_azure.pid)" 2>/dev/null || true
  sleep 2
  for g in azure_web azure_db; do for c in cpu cpuacct memory blkio; do rmdir $CG/$c/$g 2>/dev/null || true; done; done
}

"$@"
