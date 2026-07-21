-- Base de datos y tablas para el Sistema Distribuido de Envío de Tareas

CREATE DATABASE IF NOT EXISTS tareas_db;
USE tareas_db;

-- 1. Tabla estudiantes
CREATE TABLE IF NOT EXISTS estudiantes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    codigo VARCHAR(20) NOT NULL UNIQUE,
    nombre VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Tabla tareas
CREATE TABLE IF NOT EXISTS tareas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    codigo VARCHAR(20) NOT NULL UNIQUE,
    titulo VARCHAR(200) NOT NULL,
    descripcion TEXT NOT NULL,
    fecha_limite DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Tabla entregas
CREATE TABLE IF NOT EXISTS entregas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tarea_id INT NOT NULL,
    estudiante_id INT NOT NULL,
    respuesta_texto TEXT NOT NULL,
    fecha_entrega TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_entregas_tarea FOREIGN KEY (tarea_id) REFERENCES tareas(id) ON DELETE CASCADE,
    CONSTRAINT fk_entregas_estudiante FOREIGN KEY (estudiante_id) REFERENCES estudiantes(id) ON DELETE CASCADE,
    CONSTRAINT uq_tarea_estudiante UNIQUE (tarea_id, estudiante_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Creación del usuario de aplicación dedicado (no root)
CREATE USER IF NOT EXISTS 'tareas_user'@'%' IDENTIFIED WITH mysql_native_password BY 'tareas_password';
ALTER USER 'tareas_user'@'%' IDENTIFIED WITH mysql_native_password BY 'tareas_password';
GRANT ALL PRIVILEGES ON tareas_db.* TO 'tareas_user'@'%';

-- 5. Creación del usuario de replicación con mysql_native_password
CREATE USER IF NOT EXISTS 'repl'@'%' IDENTIFIED WITH mysql_native_password BY 'repl_password';
ALTER USER 'repl'@'%' IDENTIFIED WITH mysql_native_password BY 'repl_password';
GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%';
FLUSH PRIVILEGES;

-- 6. Precarga de datos de prueba

-- Estudiantes (Contraseña por defecto: password123)
INSERT INTO estudiantes (codigo, nombre, email, password_hash) VALUES
('EST001', 'Juan Pérez', 'juan.perez@estudiante.edu', 'scrypt:32768:8:1$UTpkuiJKctrseLSP$d3a5a3fa8a2d969bb1c613ac7d935447ee8c3872bcb7a852d27aa4d8057ad4d801febbf2742963cfbeedb1df973e5007976053ac06af0b143c2259d8bb75b61f'),
('EST002', 'María Gómez', 'maria.gomez@estudiante.edu', 'scrypt:32768:8:1$UTpkuiJKctrseLSP$d3a5a3fa8a2d969bb1c613ac7d935447ee8c3872bcb7a852d27aa4d8057ad4d801febbf2742963cfbeedb1df973e5007976053ac06af0b143c2259d8bb75b61f'),
('EST003', 'Carlos Rodríguez', 'carlos.rodriguez@estudiante.edu', 'scrypt:32768:8:1$UTpkuiJKctrseLSP$d3a5a3fa8a2d969bb1c613ac7d935447ee8c3872bcb7a852d27aa4d8057ad4d801febbf2742963cfbeedb1df973e5007976053ac06af0b143c2259d8bb75b61f')
ON DUPLICATE KEY UPDATE nombre=VALUES(nombre);

-- Tareas (3 activas en el futuro, 2 vencidas en el pasado)
INSERT INTO tareas (codigo, titulo, descripcion, fecha_limite) VALUES
('TAR-101', 'Sistemas Distribuidos: Algoritmos de Consenso', 'Implementar un resumen ejecutivo y análisis comparativo entre Raft y Paxos para sistemas tolerantes a fallos.', DATE_ADD(NOW(), INTERVAL 5 DAY)),
('TAR-102', 'Redes: Simulación de Balanceo NGINX', 'Configurar un clúster NGINX con pesos para repartir carga entre 3 réplicas web y documentar la distribución.', DATE_ADD(NOW(), INTERVAL 3 DAY)),
('TAR-103', 'Bases de Datos: Replicación MySQL Master-Slave', 'Configurar replicación binlog entre un nodo Master y un Slave en MySQL 8.0 y verificar sincronización.', DATE_ADD(NOW(), INTERVAL 7 DAY)),
('TAR-104', 'Taller 1: Fundamentos de Docker Compose (VENCIDA)', 'Crear un archivo docker-compose básico para orquestar un backend en Python y una base de datos.', DATE_SUB(NOW(), INTERVAL 2 DAY)),
('TAR-105', 'Práctica 0: Introducción a Jinja2 y Flask (VENCIDA)', 'Desarrollar una plantilla base modular con Bootstrap 5 y paso de parámetros desde Flask.', DATE_SUB(NOW(), INTERVAL 5 DAY))
ON DUPLICATE KEY UPDATE titulo=VALUES(titulo);
