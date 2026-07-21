# Sistema Distribuido de Envío de Tareas

Sistema web distribuido desarrollado en Python/Flask para la entrega de tareas por parte de estudiantes, con balanceo de carga por pesos vía NGINX, replicación asíncrona Master-Slave en MySQL 8.0 y orquestación con Docker Compose.

---

## Arquitectura del Sistema

```
Usuario / Locust → NGINX (Weight 3:2:1) → [app_nodo1 | app_nodo2 | app_nodo3]
                                                   │
                                                   ▼
                                           MySQL Master (Read/Write)
                                                   │ (Binlog Replication)
                                                   ▼
                                           MySQL Slave (Read-Only Replica)
```

---

## 5 Puntos de Configuración y Seguridad

1. **Usuario Dedicado de Aplicación**:
   - La aplicación web interactúa con MySQL a través del usuario no-root `tareas_user` (con contraseña `tareas_password`) que posee permisos otorgados exclusivamente sobre la base de datos `tareas_db`.
2. **Usuario Dedicado de Replicación**:
   - El usuario `repl` (contraseña `repl_password`) gestiona la replicación binlog entre `mysql-master` y `mysql-slave`.
3. **Red Interna Aislada**:
   - Los nodos `app_nodo1`, `app_nodo2` y `app_nodo3` solo escuchan en el puerto `5000` dentro de la red privada `tareas_net` y NO exponen puertos directamente al host. Únicamente NGINX expone el puerto `80` públicamente.
4. **Verificación de Salud e Idempotencia**:
   - `mysql-master` incluye `healthcheck` con `mysqladmin ping -u root -p$$MYSQL_ROOT_PASSWORD`.
   - `01_setup_slave.sh` verifica `SHOW SLAVE STATUS` antes de reconfigurar la replicación para garantizar idempotencia al reiniciar contenedores.
5. **Ajuste de Workers Gunicorn (Nota para Fase 6)**:
   - Para las pruebas de carga masiva con Locust en la Fase 6, la configuración de Gunicorn en `app/Dockerfile` puede ajustarse aumentando el número de `--workers` y `--threads` por nodo para maximizar el rendimiento distribuido del clúster.

---

## Reset Limpio del Entorno

Si requieres reiniciar el entorno por completo y forzar la re-ejecución de los scripts de inicialización SQL (`01_schema.sql` y `01_setup_slave.sh`), debes eliminar los volúmenes persistentes asociados ejecutando:

```bash
docker compose down -v
```

> **Nota:** No uses únicamente `docker compose down`, ya que esto conservaría los volúmenes de MySQL (`mysql_master_data` y `mysql_slave_data`) e impedirá la inicialización limpia del esquema y la réplica.

---

## Guía de Despliegue

```bash
# 1. Clonar repositorio
git clone <url-repositorio>
cd proyecto-tareas-distribuido

# 2. Levantar la infraestructura distribuida
docker compose up -d --build

# 3. Verificar estado de los contenedores
docker compose ps
```
