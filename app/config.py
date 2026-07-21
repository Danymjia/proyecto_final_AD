import os
import socket
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'super-secret-key-default')
    
    MYSQL_HOST = os.environ.get('MYSQL_HOST')
    MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
    MYSQL_DATABASE = os.environ.get('MYSQL_DATABASE', 'tareas_db')
    MYSQL_USER = os.environ.get('MYSQL_USER', 'tareas_user')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', 'tareas_password')

    def _can_resolve_mysql(host):
        if not host or host == 'sqlite':
            return False
        try:
            socket.gethostbyname(host)
            return True
        except socket.gaierror:
            return False

    # If MYSQL_HOST is specified AND resolvable in current network, use MySQL, else fallback to SQLite
    if _can_resolve_mysql(MYSQL_HOST):
        SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}?charset=utf8mb4"
    else:
        base_dir = os.path.abspath(os.path.dirname(__file__))
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(base_dir, 'app.db')}"

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Configuración explícita del Pool de Conexiones de SQLAlchemy
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 5,
        'max_overflow': 5,
        'pool_recycle': 280,
        'pool_pre_ping': True
    }

    NODE_NAME = os.environ.get('NODE_NAME', os.environ.get('HOSTNAME', 'nodo_local'))
