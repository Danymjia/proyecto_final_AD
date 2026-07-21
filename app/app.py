import os
import sys

# Ensure app directory is in python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from config import Config
from extensions import db, login_manager
from models import Estudiante
from routes.auth import auth_bp
from routes.tareas import tareas_bp
from routes.entregas import entregas_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(Estudiante, int(user_id))

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(tareas_bp)
    app.register_blueprint(entregas_bp)

    return app

app = create_app()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=True)
