"""
Módulo de gestión de voluntarios
"""
from flask import Blueprint

voluntarios_bp = Blueprint('voluntarios', __name__)

from app.voluntarios import routes
