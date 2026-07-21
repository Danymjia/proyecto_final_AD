import os
import sys
import unittest
from datetime import datetime, timedelta

# Ensure app is importable
app_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app')
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from app import create_app
from extensions import db
from models import Estudiante, Tarea, Entrega
from sqlalchemy.exc import IntegrityError

class Phase1TestCase(unittest.TestCase):

    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()
            
            # Setup sample student
            student = Estudiante(codigo="EST100", nombre="Test Student", email="test@student.edu")
            student.set_password("pass123")
            db.session.add(student)

            # Setup active task
            task_active = Tarea(
                codigo="TAR-ACT",
                titulo="Active Task",
                descripcion="Task description active",
                fecha_limite=datetime.now() + timedelta(days=2)
            )

            # Setup expired task
            task_expired = Tarea(
                codigo="TAR-EXP",
                titulo="Expired Task",
                descripcion="Task description expired",
                fecha_limite=datetime.now() - timedelta(days=2)
            )

            db.session.add(task_active)
            db.session.add(task_expired)
            db.session.commit()

            self.student_id = student.id
            self.task_active_id = task_active.id
            self.task_expired_id = task_expired.id

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def login(self, identifier="EST100", password="pass123"):
        return self.client.post('/login', data=dict(
            login_identifier=identifier,
            password=password
        ), follow_redirects=True)

    def test_01_login_success_and_failure(self):
        # Invalid credentials
        res_fail = self.login("EST100", "wrongpass")
        self.assertIn("Credenciales inválidas", res_fail.get_data(as_text=True))

        # Valid credentials
        res_ok = self.login("EST100", "pass123")
        self.assertIn("Bienvenido", res_ok.get_data(as_text=True))

    def test_02_task_submission_active_task(self):
        self.login("EST100", "pass123")
        res = self.client.post(f'/tareas/{self.task_active_id}/entregar', data=dict(
            respuesta_texto="Respuesta valida a la tarea activa"
        ), follow_redirects=True)

        self.assertIn("Tarea entregada exitosamente", res.get_data(as_text=True))

    def test_03_task_submission_expired_task(self):
        self.login("EST100", "pass123")
        res = self.client.post(f'/tareas/{self.task_expired_id}/entregar', data=dict(
            respuesta_texto="Respuesta tardia"
        ), follow_redirects=True)

        self.assertIn("El plazo para enviar esta tarea ya ha vencido", res.get_data(as_text=True))

    def test_04_duplicate_task_submission_route_level(self):
        self.login("EST100", "pass123")

        # First submission
        self.client.post(f'/tareas/{self.task_active_id}/entregar', data=dict(
            respuesta_texto="Primera entrega"
        ), follow_redirects=True)

        # Second submission (route-level check catch)
        res_dup = self.client.post(f'/tareas/{self.task_active_id}/entregar', data=dict(
            respuesta_texto="Segunda entrega duplicada"
        ), follow_redirects=True)

        self.assertIn("Ya has enviado una respuesta para esta tarea anteriormente", res_dup.get_data(as_text=True))

    def test_05_db_level_unique_constraint(self):
        """Verifica que la restricción UNIQUE(tarea_id, estudiante_id) falle a nivel de ORM / BD."""
        with self.app.app_context():
            e1 = Entrega(tarea_id=self.task_active_id, estudiante_id=self.student_id, respuesta_texto="Respuesta 1")
            e2 = Entrega(tarea_id=self.task_active_id, estudiante_id=self.student_id, respuesta_texto="Respuesta 2")
            
            db.session.add(e1)
            db.session.commit()

            db.session.add(e2)
            with self.assertRaises(IntegrityError):
                db.session.commit()
            db.session.rollback()

if __name__ == '__main__':
    unittest.main()
