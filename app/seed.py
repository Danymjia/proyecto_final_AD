import os
import sys
from datetime import datetime, timedelta

app_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(app_dir)
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from app import app
from extensions import db
from models import Estudiante, Tarea, Entrega

def seed_database():
    with app.app_context():
        db.create_all()
        print("[+] Verificando datos iniciales...")

        # 1. Precargar Estudiantes
        if Estudiante.query.count() == 0:
            estudiantes = [
                Estudiante(codigo="EST001", nombre="Juan Pérez", email="juan.perez@estudiante.edu"),
                Estudiante(codigo="EST002", nombre="María Gómez", email="maria.gomez@estudiante.edu"),
                Estudiante(codigo="EST003", nombre="Carlos Rodríguez", email="carlos.rodriguez@estudiante.edu"),
            ]
            for est in estudiantes:
                est.set_password("password123")
                db.session.add(est)
            print("  [OK] 3 estudiantes creados.")

        # 2. Precargar Tareas (al menos 5 tareas con distintas fechas límite)
        if Tarea.query.count() == 0:
            ahora = datetime.now()
            tareas = [
                Tarea(
                    codigo="TAR-101",
                    titulo="Sistemas Distribuidos: Algoritmos de Consenso",
                    descripcion="Implementar un resumen ejecutivo y análisis comparativo entre Raft y Paxos para sistemas tolerantes a fallos.",
                    fecha_limite=ahora + timedelta(days=5)
                ),
                Tarea(
                    codigo="TAR-102",
                    titulo="Redes: Simulación de Balanceo NGINX",
                    descripcion="Configurar un clúster NGINX con pesos para repartir carga entre 3 réplicas web y documentar la distribución.",
                    fecha_limite=ahora + timedelta(days=3)
                ),
                Tarea(
                    codigo="TAR-103",
                    titulo="Bases de Datos: Replicación MySQL Master-Slave",
                    descripcion="Configurar replicación binlog entre un nodo Master y un Slave en MySQL 8.0 y verificar sincronización.",
                    fecha_limite=ahora + timedelta(days=7)
                ),
                Tarea(
                    codigo="TAR-104",
                    titulo="Taller 1: Fundamentos de Docker Compose (VENCIDA)",
                    descripcion="Crear un archivo docker-compose básico para orquestar un backend en Python y una base de datos.",
                    fecha_limite=ahora - timedelta(days=2) # Vencida
                ),
                Tarea(
                    codigo="TAR-105",
                    titulo="Práctica 0: Introducción a Jinja2 y Flask (VENCIDA)",
                    descripcion="Desarrollar una plantilla base modular con Bootstrap 5 y paso de parámetros desde Flask.",
                    fecha_limite=ahora - timedelta(days=5) # Vencida
                ),
            ]
            for tar in tareas:
                db.session.add(tar)
            print("  [OK] 5 tareas creadas (3 activas, 2 vencidas).")

        db.session.commit()
        print("[SUCCESS] Semilla de datos completada exitosamente!")

if __name__ == '__main__':
    seed_database()
