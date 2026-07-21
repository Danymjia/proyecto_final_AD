from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db

class Estudiante(UserMixin, db.Model):
    __tablename__ = 'estudiantes'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    codigo = db.Column(db.String(20), unique=True, nullable=False)
    nombre = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    entregas = db.relationship('Entrega', backref='estudiante', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<Estudiante {self.codigo} - {self.nombre}>'


class Tarea(db.Model):
    __tablename__ = 'tareas'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    codigo = db.Column(db.String(20), unique=True, nullable=False)
    titulo = db.Column(db.String(200), nullable=False)
    descripcion = db.Column(db.Text, nullable=False)
    fecha_limite = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    entregas = db.relationship('Entrega', backref='tarea', lazy=True)

    @property
    def esta_vencida(self):
        return datetime.now() > self.fecha_limite

    def __repr__(self):
        return f'<Tarea {self.codigo} - {self.titulo}>'


class Entrega(db.Model):
    __tablename__ = 'entregas'
    __table_args__ = (
        db.UniqueConstraint('tarea_id', 'estudiante_id', name='uq_tarea_estudiante'),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tarea_id = db.Column(db.Integer, db.ForeignKey('tareas.id'), nullable=False)
    estudiante_id = db.Column(db.Integer, db.ForeignKey('estudiantes.id'), nullable=False)
    respuesta_texto = db.Column(db.Text, nullable=False)
    fecha_entrega = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Entrega Tarea:{self.tarea_id} Estudiante:{self.estudiante_id}>'
