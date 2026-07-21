# Informe Técnico: Sistema Distribuido de Envío de Tareas

---

## 1. Arquitectura del Sistema

El sistema implementa una arquitectura distribuida tolerante a fallos y altamente escalable para la gestión y envío de tareas universitarias. Está compuesto por un balanceador de carga de entrada, un clúster de aplicación stateless con balanceo ponderado y un clúster de almacenamiento relacional con replicación Master-Slave.

### Diagrama de Arquitectura
```
                      +-----------------------------+
                      |     Clientes / Locust       |
                      +--------------+--------------+
                                     | (HTTP :80)
                                     v
                      +-----------------------------+
                      |   NGINX Load Balancer       |
                      |  (Upstream Weight 3:2:1)    |
                      +--+-----------+-----------+--+
                         |           |           |
             Weight=3    |  Weight=2 |  Weight=1 |
             (50% traffic)           (33.3%)     (16.7%)
                         v           v           v
                     +-------+   +-------+   +-------+
                     | App   |   | App   |   | App   |
                     | Nodo1 |   | Nodo2 |   | Nodo3 |
                     +---+---+   +---+---+   +---+---+
                         |           |           |
                         +-----+-----+-----------+
                               |
                               | (Escritura/Lectura App)
                               v
                     +-------------------+
                     |   MySQL Master    |
                     |    (Port 3306)    |
                     +---------+---------+
                               |
                               | Replicación Asíncrona (binlog)
                               v
                     +-------------------+
                     |    MySQL Slave    |
                     | (Réplica Lectura) |
                     +-------------------+
```

### Componentes de Infraestructura

1. **NGINX Load Balancer (`nginx_balancer`)**:
   - Actúa como Reverse Proxy e Ingress Controller en el puerto `80`.
   - Distribuye el tráfico web entrante entre los 3 nodos del backend utilizando el algoritmo `round-robin` con pesos explícitos (`weight=3`, `weight=2`, `weight=1`).
   - Inyecta cabeceras HTTP estándar (`X-Real-IP`, `X-Forwarded-For`, `X-Forwarded-Proto`) para mantener la trazabilidad de peticiones.

2. **Backend Distribuido (3 Réplicas Flask + Gunicorn)**:
   - Contenedores idénticos: `app_nodo1`, `app_nodo2`, `app_nodo3`.
   - Servidor WSGI de producción **Gunicorn** configurado con modelo híbrido: `4 workers`, `2 threads` por worker (`worker-class gthread`), permitiendo hasta 24 solicitudes concurrentes por nodo.
   - Cada nodo expone su identificador único vía variable de entorno `NODE_NAME` impreso en el pie de página de la interfaz web para fines de auditoría y verificación visual del balanceo.
   - **Seguridad de Sesión Multi-Nodo**: Los 3 nodos comparten exactamente la misma `SECRET_KEY` definida en el entorno, lo que garantiza que las cookies de sesión firmadas sean validadas por cualquier nodo sin provocar deslogueos aleatorios.

3. **Clúster de Base de Datos MySQL 8.0**:
   - **`mysql-master`**: Instancia principal de lectura/escritura (`server-id=1`). Mantiene activo el registro de transacciones binarias (`log-bin=mysql-bin`).
   - **`mysql-slave`**: Réplica de solo lectura (`server-id=2`). Sincroniza datos en tiempo real mediante un hilo receptor (I/O thread) y un hilo aplicador (SQL thread) de binlog.
   - **Replicación Segura**: Usuario dedicado `repl` configurado con `mysql_native_password` y autenticación pública `GET_MASTER_PUBLIC_KEY=1`.

4. **Red e Inmutabilidad**:
   - Red privada virtual de Docker (`tareas_net`, subred puente).
   - Volúmenes persistentes independientes: `mysql_master_data` y `mysql_slave_data`.

---

## 2. Justificación del Balanceo de Carga (Pesos 3:2:1)

El algoritmo de distribución por pesos (`weighted round-robin`) en NGINX se utiliza para modelar entornos heterogéneos donde la infraestructura subyacente posee capacidades disímiles de cómputo y memoria.

### Distribución Teórica del Tráfico

$$Suma\ de\ pesos = 3 + 2 + 1 = 6$$

- **`app_nodo1`** ($\text{Peso } 3$): Recibe $\frac{3}{6} = 50.0\%$ del tráfico total. Ideal para nodos con mayor asignación de CPU/RAM.
- **`app_nodo2`** ($\text{Peso } 2$): Recibe $\frac{2}{6} = 33.3\%$ del tráfico total. Nodos de capacidad intermedia.
- **`app_nodo3`** ($\text{Peso } 1$): Recibe $\frac{1}{6} = 16.7\%$ del tráfico total. Nodos auxiliares o de menor capacidad.

### Validación Empírica

Durante las pruebas automatizadas de distribución (60 solicitudes consecutivas en ciclo):
- `app_nodo1`: 30 peticiones (**50.0%**)
- `app_nodo2`: 20 peticiones (**33.3%**)
- `app_nodo3`: 10 peticiones (**16.7%**)

Esta estrategia evita la saturación de nodos con menores recursos mientras maximiza el rendimiento general del clúster.

---

## 3. Diseño e Implementación de la Replicación MySQL

La replicación en MySQL 8.0 se configuró de forma asíncrona basada en eventos de registro binario (binary log).

### Flujo de Sincronización
1. Toda transacción de escritura (`INSERT`, `UPDATE`, `DELETE`) efectuada en `mysql-master` se escribe en `mysql-bin.00000X`.
2. El hilo I/O de `mysql-slave` se conecta a `mysql-master` mediante el usuario `repl`, lee los eventos del binlog y los almacena localmente en los `relay logs`.
3. El hilo SQL de `mysql-slave` lee secuencialmente los `relay logs` y aplica las transacciones sobre las tablas de `mysql-slave`.

### Idempotencia e Inicialización Automatizada
- **Inicialización de Esquema (`00_schema.sql`)**: Se garantiza que el esquema de base de datos se cree en `mysql-slave` antes de ejecutar la directiva `CHANGE MASTER TO`, evitando fallos `Slave_SQL_Running: No` por falta de tablas objetivo.
- **Script Autónomo (`01_setup_slave.sh`)**: Verifica activamente mediante `SHOW SLAVE STATUS` si la replicación ya está en ejecución. Si no está activa, consulta dinámicamente el archivo y posición actuales de `SHOW MASTER STATUS` en el Master e inicia la replicación.

---

## 4. Resultados de las Pruebas de Carga (Locust)

Las pruebas de carga se ejecutaron en modo *headless* utilizando Locust contra la dirección del balanceador NGINX (`http://localhost`).

### Resumen de Métricas de Rendimiento

| Concurrencia (Usuarios Virtuales) | Solicitudes Totales | RPS (Reqs/Seg) | Latencia Promedio | Latencia Mediana (p50) | Latencia Percentil 95 (p95) | Tasa de Errores |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **10 Usuarios** | 68 reqs | **3.31 req/s** | 21 ms | 14 ms | 48 ms | **0.00%** |
| **50 Usuarios** | 355 reqs | **17.53 req/s** | 25 ms | 16 ms | 83 ms | **0.00%** |
| **100 Usuarios** | 677 reqs | **33.97 req/s** | 38 ms | 21 ms | 140 ms | **0.00%** |

### Desglose por Endpoint (100 Usuarios Concurridos)

| Endpoint | Método | Solicitudes | RPS | Latencia Prom. | p50 | p95 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `/login` | POST | 100 | 5.02 req/s | 69 ms | 48 ms | 210 ms |
| `/tareas` (Listar) | GET | 224 | 11.24 req/s | 27 ms | 16 ms | 110 ms |
| `/tareas/1` (Detalle) | GET | 142 | 7.12 req/s | 26 ms | 16 ms | 110 ms |
| `/tareas/1/entregar` | POST | 66 | 3.31 req/s | 74 ms | 64 ms | 190 ms |
| `/mis-entregas` | GET | 145 | 7.28 req/s | 28 ms | 17 ms | 110 ms |

### Uso de Recursos del Clúster (`docker stats`)

- **Contenedores de Aplicación**:
  - `app_nodo1` (Peso 3): CPU 5.50%, Memoria 191.6 MiB, Tráfico Red **392 kB / 1.24 MB** (~**50.0%** del tráfico backend)
  - `app_nodo2` (Peso 2): CPU 4.98%, Memoria 192.5 MiB, Tráfico Red **273 kB / 822 kB** (~**33.3%** del tráfico backend)
  - `app_nodo3` (Peso 1): CPU 1.58%, Memoria 192.7 MiB, Tráfico Red **144 kB / 396 kB** (~**16.7%** del tráfico backend)
- **Balanceador e Infraestructura de Datos**:
  - `nginx_balancer`: CPU 1.28%, Memoria 2.6 MiB, Tráfico Red 2.4 MB / 2.39 MB
  - `mysql-master`: CPU 4.97%, Memoria 430.1 MiB
  - `mysql-slave`: CPU 0.53%, Memoria 420.6 MiB

---

## 5. Conclusiones y Recomendaciones

### Conclusiones
1. **Escalabilidad Horizontal Efectiva**: El balanceo ponderado 3:2:1 redujo eficientemente la latencia agregada y mantuvo los percentiles p95 por debajo de 150 ms incluso bajo carga sostenida de 100 usuarios simultáneos.
2. **Consistencia de Sesiones**: La clave de sesión unificada (`SECRET_KEY`) previno deslogueos intermitentes al alternar peticiones entre los tres nodos web.
3. **Alta Disponibilidad de Almacenamiento**: La replicación en tiempo real garantizó la propagación instantánea de transacciones sin impacto detectable en el rendimiento del backend.

### Recomendaciones de Evolución Futura
- **Separación de Lectura/Escritura (Read/Write Splitting)**: Configurar la aplicación web para dirigir las consultas `SELECT` de lectura pesada (ej. `/tareas`, `/mis-entregas`) al nodo `mysql-slave`, reservando `mysql-master` exclusivamente para transacciones de escritura (`POST /entregar`).
- **Capa de Caching Distribuido (Redis)**: Incorporar un clúster Redis para almacenar sesiones de usuario y hacer caché de la lista de tareas activas.
- **Failover Automatizado de Base de Datos**: Integrar herramientas como Orchestrator o ProxySQL para conmutación automática por error en caso de caída del máster MySQL.
