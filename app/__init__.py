"""
Inicialización de la aplicación Flask
"""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_cors import CORS
from config.config import config
import os

# Inicializar extensiones
db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()

def create_app(config_name=None):
    """Factory para crear la aplicación Flask"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Inicializar extensiones con la app
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    CORS(app)
    
    # Configurar login manager
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor inicia sesión para acceder a esta página.'
    login_manager.login_message_category = 'info'
    
    # Registrar blueprints
    from app.auth import auth_bp
    from app.user import user_bp
    from app.voluntarios import voluntarios_bp
    from app.solicitud_ins import solicitud_bp
    from app.api import api_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(user_bp, url_prefix='/user')
    app.register_blueprint(voluntarios_bp, url_prefix='/voluntarios')
    app.register_blueprint(solicitud_bp, url_prefix='/solicitudes')
    app.register_blueprint(api_bp, url_prefix='/api')
    
    # Ruta principal
    @app.route('/')
    def index():
        return {
            'status': 'success',
            'message': 'Sistema de Gestión de Voluntarios - API activa',
            'version': '1.0.0'
        }
    
    # Crear tablas si no existen
    with app.app_context():
        db.create_all()
    
    return app
