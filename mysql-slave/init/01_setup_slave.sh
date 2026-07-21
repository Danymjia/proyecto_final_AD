#!/bin/bash
set -e

echo "[+] Iniciando script de configuración de replicación para MySQL Slave..."

MYSQL_ROOT_PWD="${MYSQL_ROOT_PASSWORD:-root_password}"
MASTER_HOST="mysql-master"

# 1. Verificación de Idempotencia: comprobar si el slave ya se encuentra replicando
SLAVE_RUNNING=$(mysql -u root -p"$MYSQL_ROOT_PWD" -N -e "SHOW SLAVE STATUS\G" 2>/dev/null | grep -i "Slave_IO_Running: Yes" || true)

if [ -n "$SLAVE_RUNNING" ]; then
    echo "[!] El esclavo ya está replicando activamente. Omitiendo reconfiguración para mantener idempotencia."
    exit 0
fi

# 2. Bucle de espera / retry al Master hasta que esté listo y con el binlog preparado
echo "[+] Esperando disponibilidad del nodo mysql-master..."
MAX_TRIES=30
TRIES=0
until mysql -h "$MASTER_HOST" -u root -p"$MYSQL_ROOT_PWD" -e "SELECT 1;" >/dev/null 2>&1; do
    TRIES=$((TRIES + 1))
    if [ "$TRIES" -ge "$MAX_TRIES" ]; then
        echo "[-] Error: Se superó el tiempo máximo de espera para conectar con mysql-master."
        exit 1
    fi
    echo "  [.] mysql-master no está listo aún. Reintentando (${TRIES}/${MAX_TRIES})..."
    sleep 2
done

echo "[+] Conexión establecida con mysql-master."

# 3. Obtención dinámica de SHOW MASTER STATUS (archivo binlog y posición actual)
MASTER_STATUS=$(mysql -h "$MASTER_HOST" -u root -p"$MYSQL_ROOT_PWD" -N -e "SHOW MASTER STATUS;" 2>/dev/null || true)

if [ -z "$MASTER_STATUS" ]; then
    echo "[-] Error: No se pudo obtener SHOW MASTER STATUS de mysql-master. Verifique que log-bin esté habilitado."
    exit 1
fi

LOG_FILE=$(echo "$MASTER_STATUS" | awk '{print $1}')
LOG_POS=$(echo "$MASTER_STATUS" | awk '{print $2}')

echo "[+] Datos de replicación obtenidos de mysql-master:"
echo "    - Archivo Log: $LOG_FILE"
echo "    - Posición Log: $LOG_POS"

# 4. Configurar e iniciar replicación en el Slave con GET_MASTER_PUBLIC_KEY=1
echo "[+] Ejecutando CHANGE MASTER TO e iniciando réplica..."
mysql -u root -p"$MYSQL_ROOT_PWD" <<EOF
STOP SLAVE;
CHANGE MASTER TO
  MASTER_HOST='$MASTER_HOST',
  MASTER_USER='repl',
  MASTER_PASSWORD='repl_password',
  MASTER_LOG_FILE='$LOG_FILE',
  MASTER_LOG_POS=$LOG_POS,
  GET_MASTER_PUBLIC_KEY=1;
START SLAVE;
EOF

echo "[+] Replicación configurada e iniciada exitosamente."
