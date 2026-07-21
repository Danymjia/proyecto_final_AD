# Sistema Distribuido de Envío de Tareas

Un sistema distribuido completo, escalable y tolerante a fallos para la gestión y entrega de tareas universitarias, construido con **Flask (Python)**, **NGINX**, **MySQL 8.0 Master-Slave** y orquestado mediante **Docker Compose**.

---

## 🏛️ Arquitectura del Sistema

```
                      +-----------------------------+
                      |       Navegador / HTTP      |
                      +--------------+--------------+
                                     | (Puerto 80)
                                     v
                      +-----------------------------+
                      |   NGINX Load Balancer       |
                      |  (Upstream Weight 3:2:1)    |
                      +--+-----------+-----------+--+
                         |           |           |
             Weight=3    |  Weight=2 |  Weight=1 |
             (50% carga)             (33.3%)     (16.7%)
                         v           v           v
                     +-------+   +-------+   +-------+
                     | App   |   | App   |   | App   |
                     | Nodo1 |   | Nodo2 |   | Nodo3 |
                     +---+---+   +---+---+   +---+---+
                         |           |           |
                         +-----+-----+-----------+
                               |
                               v
                     +-------------------+
                     |   MySQL Master    |
                     | (Escritura/Lec.)  |
                     +---------+---------+
                               |
                               | Replicación binlog
                               v
                     +-------------------+
                     |    MySQL Slave    |
                     | (Réplica Lectura) |
                     +-------------------+
```

---

## 🚀 Guía de Inicio Rápido

### Requisitos Previos
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) en ejecución.
- Python 3.10+ (para ejecutar la suite de pruebas local).

### Pasos de Despliegue con Docker Compose

1. **Clonar el repositorio**:
   ```bash
   git clone <url-del-repositorio>
   cd "Proyecto Final"
   ```

2. **Iniciar el Clúster Distribuido**:
   ```bash
   docker compose up -d --build
   ```

3. **Verificar el estado de los contenedores**:
   ```bash
   docker compose ps
   ```
   *Debe mostrar los 6 contenedores (`nginx_balancer`, `app_nodo1`, `app_nodo2`, `app_nodo3`, `mysql-master`, `mysql-slave`) en estado `Up`.*

4. **Acceder a la Aplicación**:
   Navega en tu explorador web a:
   [http://localhost](http://localhost)

---

## 🔑 Credenciales de Prueba

El sistema precarga automáticamente 100 estudiantes de prueba en la base de datos:

- **Código de Estudiante**: `EST001`, `EST002`, ..., `EST100`
- **Contraseña**: `password123`

---

## ⚠️ Reset Limpio del Entorno

> **IMPORTANTE:** Los scripts de inicialización de la base de datos en `/docker-entrypoint-initdb.d/` (`01_schema.sql` en Master y `00_schema.sql`/`01_setup_slave.sh` en Slave) **solo se ejecutan automáticamente la primera vez que los volúmenes de datos de MySQL están totalmente vacíos**.

Para reiniciar completamente el clúster desde cero, eliminando volúmenes persistentes y permitiendo una re-inicialización limpia del esquema y la replicación, ejecuta:

```bash
docker compose down -v
```

> ❌ **Nota:** No uses solo `docker compose down`, ya que preservará los volúmenes `mysql_master_data` y `mysql_slave_data`, impidiendo que los scripts de inicialización SQL se vuelvan a ejecutar.

---

## 🧪 Ejecución de Pruebas

### 1. Entorno Virtual Python (Local)
```bash
python -m venv .venv
# En Windows:
.venv\Scripts\activate
pip install -r app/requirements.txt
```

### 2. Pruebas Funcionales (Pytest)
Para ejecutar la suite automatizada de pruebas funcionales (login, entregas, plazo vencido, entrega duplicada, identificador del nodo):
```bash
pytest tests/test_functional.py -v
```

### 3. Prueba de Verificación de Replicación MySQL Master-Slave
Para validar la propagación de transacciones en tiempo real entre el nodo Master y la réplica Slave:
```bash
python tests/test_replication.py
```

### 4. Pruebas de Carga Concurrente (Locust)
Ejecuta la simulación de pruebas de carga en modo headless contra NGINX:
```bash
# 10 usuarios concurrentes
locust -f tests/locustfile.py --headless -u 10 -r 2 --run-time 20s --host http://localhost

# 50 usuarios concurrentes
locust -f tests/locustfile.py --headless -u 50 -r 10 --run-time 20s --host http://localhost

# 100 usuarios concurrentes
locust -f tests/locustfile.py --headless -u 100 -r 20 --run-time 20s --host http://localhost
```

---

## 📂 Estructura del Proyecto

```
.
├── app/
│   ├── routes/             # Controladores Blueprint (auth, tareas, entregas)
│   ├── templates/          # Plantillas HTML con Jinja2 y Bootstrap 5
│   ├── app.py              # Creación e inicialización de la app Flask
│   ├── config.py           # Configuración (SQLAlchemy, Pool, SECRET_KEY, NODE_NAME)
│   ├── Dockerfile          # Imagen de contenedor Python + Gunicorn
│   ├── models.py            # Modelos ORM (Estudiante, Tarea, Entrega)
│   ├── requirements.txt    # Dependencias de la aplicación
│   └── seed.py             # Script de población inicial de datos
├── mysql-master/
│   ├── init/
│   │   ├── 01_schema.sql   # Esquema, permisos repl/tareas_user y 100 estudiantes
│   └── my.cnf              # Configuración MySQL Master (binlog)
├── mysql-slave/
│   ├── init/
│   │   ├── 00_schema.sql   # Creación de tablas previa a setup slave
│   │   └── 01_setup_slave.sh # Script automatizado idempotente de replicación
│   └── my.cnf              # Configuración MySQL Slave (read-only)
├── nginx/
│   └── nginx.conf          # Configuración del balanceador con pesos 3:2:1
├── tests/
│   ├── locustfile.py       # Escenario de pruebas de carga Locust
│   ├── test_functional.py  # Suite Pytest de pruebas funcionales
│   ├── test_nginx_distribution.py # Verificación de pesos NGINX
│   └── test_replication.py # Verificación en vivo Master-Slave
├── docker-compose.yml      # Orquestación de los 6 contenedores
├── informe_tecnico.md      # Informe técnico completo del proyecto
└── README.md               # Guía principal de uso
```
