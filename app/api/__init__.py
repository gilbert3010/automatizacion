"""
Módulo de API para integración con Google Forms
"""
from flask import Blueprint

api_bp = Blueprint('api', __name__)

from app.api import routes
