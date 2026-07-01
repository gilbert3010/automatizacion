"""
Rutas de autenticación
"""
from flask import request, jsonify, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app.auth import auth_bp
from app import db
from app.modulo.models import User, RolEnum
from datetime import datetime
import re

def validar_email(email):
    """Validar formato de email"""
    patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(patron, email) is not None

def validar_password(password):
    """Validar fortaleza de contraseña"""
    if len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres"
    if not re.search(r'[A-Z]', password):
        return False, "La contraseña debe contener al menos una mayúscula"
    if not re.search(r'[a-z]', password):
        return False, "La contraseña debe contener al menos una minúscula"
    if not re.search(r'[0-9]', password):
        return False, "La contraseña debe contener al menos un número"
    return True, "Contraseña válida"

@auth_bp.route('/register', methods=['POST'])
def register():
    """Registrar nuevo usuario"""
    try:
        data = request.get_json()
        
        # Validar datos requeridos
        if not all(k in data for k in ['username', 'email', 'password']):
            return jsonify({
                'status': 'error',
                'message': 'Faltan datos requeridos: username, email, password'
            }), 400
        
        username = data['username'].strip()
        email = data['email'].strip().lower()
        password = data['password']
        
        # Validaciones
        if len(username) < 3:
            return jsonify({
                'status': 'error',
                'message': 'El nombre de usuario debe tener al menos 3 caracteres'
            }), 400
        
        if not validar_email(email):
            return jsonify({
                'status': 'error',
                'message': 'Email inválido'
            }), 400
        
        valido, mensaje = validar_password(password)
        if not valido:
            return jsonify({
                'status': 'error',
                'message': mensaje
            }), 400
        
        # Verificar si el usuario ya existe
        if User.query.filter_by(username=username).first():
            return jsonify({
                'status': 'error',
                'message': 'El nombre de usuario ya está en uso'
            }), 409
        
        if User.query.filter_by(email=email).first():
            return jsonify({
                'status': 'error',
                'message': 'El email ya está registrado'
            }), 409
        
        # Crear nuevo usuario
        nuevo_usuario = User(
            username=username,
            email=email,
            rol=RolEnum.USUARIO
        )
        nuevo_usuario.set_password(password)
        
        db.session.add(nuevo_usuario)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Usuario registrado exitosamente',
            'data': {
                'id': nuevo_usuario.id,
                'username': nuevo_usuario.username,
                'email': nuevo_usuario.email,
                'rol': nuevo_usuario.rol.value
            }
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error en registro: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al registrar usuario'
        }), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """Iniciar sesión"""
    try:
        data = request.get_json()
        
        if not all(k in data for k in ['username', 'password']):
            return jsonify({
                'status': 'error',
                'message': 'Faltan datos requeridos: username, password'
            }), 400
        
        username = data['username'].strip()
        password = data['password']
        remember = data.get('remember', False)
        
        # Buscar usuario
        user = User.query.filter_by(username=username).first()
        
        if not user or not user.check_password(password):
            return jsonify({
                'status': 'error',
                'message': 'Usuario o contraseña incorrectos'
            }), 401
        
        if not user.activo:
            return jsonify({
                'status': 'error',
                'message': 'Usuario inactivo. Contacte al administrador'
            }), 403
        
        # Iniciar sesión
        login_user(user, remember=remember)
        
        # Actualizar último acceso
        user.ultimo_acceso = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Inicio de sesión exitoso',
            'data': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'rol': user.rol.value
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error en login: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al iniciar sesión'
        }), 500

@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Cerrar sesión"""
    try:
        logout_user()
        return jsonify({
            'status': 'success',
            'message': 'Sesión cerrada exitosamente'
        }), 200
    except Exception as e:
        current_app.logger.error(f"Error en logout: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al cerrar sesión'
        }), 500

@auth_bp.route('/me', methods=['GET'])
@login_required
def get_current_user():
    """Obtener información del usuario actual"""
    try:
        return jsonify({
            'status': 'success',
            'data': {
                'id': current_user.id,
                'username': current_user.username,
                'email': current_user.email,
                'rol': current_user.rol.value,
                'activo': current_user.activo,
                'fecha_creacion': current_user.fecha_creacion.isoformat(),
                'ultimo_acceso': current_user.ultimo_acceso.isoformat() if current_user.ultimo_acceso else None
            }
        }), 200
    except Exception as e:
        current_app.logger.error(f"Error al obtener usuario actual: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener información del usuario'
        }), 500

@auth_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    """Cambiar contraseña del usuario actual"""
    try:
        data = request.get_json()
        
        if not all(k in data for k in ['current_password', 'new_password']):
            return jsonify({
                'status': 'error',
                'message': 'Faltan datos requeridos: current_password, new_password'
            }), 400
        
        current_password = data['current_password']
        new_password = data['new_password']
        
        # Verificar contraseña actual
        if not current_user.check_password(current_password):
            return jsonify({
                'status': 'error',
                'message': 'Contraseña actual incorrecta'
            }), 401
        
        # Validar nueva contraseña
        valido, mensaje = validar_password(new_password)
        if not valido:
            return jsonify({
                'status': 'error',
                'message': mensaje
            }), 400
        
        # Cambiar contraseña
        current_user.set_password(new_password)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Contraseña cambiada exitosamente'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error al cambiar contraseña: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al cambiar contraseña'
        }), 500
