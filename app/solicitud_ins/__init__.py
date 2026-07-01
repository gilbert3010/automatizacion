"""
Módulo de gestión de solicitudes de inspección
"""
from flask import Blueprint

solicitud_bp = Blueprint('solicitud_ins', __name__)

from app.solicitud_ins import routes
