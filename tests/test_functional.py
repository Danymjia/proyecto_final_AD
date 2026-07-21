import pytest
import os
import sys
from datetime import datetime, timedelta

app_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app')
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

from app import create_app
from extensions import db
from models import Estudiante, Tarea, Entrega

@pytest.fixture
def app_instance():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['WTF_CSRF_ENABLED'] = False
    
    with app.app_context():
        db.create_all()
        # Seed test student
        student = Estudiante(codigo="EST_FUNC", nombre="Estudiante Funcional", email="func@test.com")
        student.set_password("password123")
        db.session.add(student)

        # Seed active task
        t_active = Tarea(
            codigo="TAR-F1",
            titulo="Tarea Funcional Activa",
            descripcion="Descripción activa",
            fecha_limite=datetime.now() + timedelta(days=2)
        )
        # Seed expired task
        t_expired = Tarea(
            codigo="TAR-F2",
            titulo="Tarea Funcional Vencida",
            descripcion="Descripción vencida",
            fecha_limite=datetime.now() - timedelta(days=2)
        )

        db.session.add(t_active)
        db.session.add(t_expired)
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app_instance):
    return app_instance.test_client()

def login_client(client, identifier="EST_FUNC", password="password123"):
    return client.post('/login', data=dict(
        login_identifier=identifier,
        password=password
    ), follow_redirects=True)

def test_login_invalid_credentials(client):
    res = login_client(client, "EST_FUNC", "wrongpass")
    assert "Credenciales inválidas" in res.get_data(as_text=True)

def test_login_successful(client):
    res = login_client(client, "EST_FUNC", "password123")
    assert "Bienvenido" in res.get_data(as_text=True)

def test_listar_tareas(client):
    login_client(client)
    res = client.get('/tareas')
    assert res.status_code == 200
    assert "Tarea Funcional Activa" in res.get_data(as_text=True)

def test_ver_detalle_tarea(client):
    login_client(client)
    res = client.get('/tareas/1')
    assert res.status_code == 200
    assert "Descripción activa" in res.get_data(as_text=True)

def test_entregar_tarea_activa(client):
    login_client(client)
    res = client.post('/tareas/1/entregar', data=dict(
        respuesta_texto="Solución funcional a la tarea activa"
    ), follow_redirects=True)
    assert "Tarea entregada exitosamente" in res.get_data(as_text=True)

def test_entregar_tarea_vencida(client):
    login_client(client)
    res = client.post('/tareas/2/entregar', data=dict(
        respuesta_texto="Intento de entrega vencida"
    ), follow_redirects=True)
    assert "El plazo para enviar esta tarea ya ha vencido" in res.get_data(as_text=True)

def test_entregar_tarea_duplicada(client):
    login_client(client)
    # Primera entrega
    client.post('/tareas/1/entregar', data=dict(respuesta_texto="Entrega 1"), follow_redirects=True)
    # Segunda entrega duplicada
    res = client.post('/tareas/1/entregar', data=dict(respuesta_texto="Entrega 2"), follow_redirects=True)
    assert "Ya has enviado una respuesta para esta tarea anteriormente" in res.get_data(as_text=True)

def test_node_identifier_in_footer(client):
    res = client.get('/login')
    assert "NODO:" in res.get_data(as_text=True)
