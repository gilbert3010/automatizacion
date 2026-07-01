"""
Rutas de gestión de usuarios
"""
from flask import request, jsonify, current_app
from flask_login import login_required, current_user
from app.user import user_bp
from app import db
from app.modulo.models import User, RolEnum
from functools import wraps

def admin_required(f):
    """Decorador para requerir rol de administrador"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({
                'status': 'error',
                'message': 'Autenticación requerida'
            }), 401
        if current_user.rol != RolEnum.ADMIN:
            return jsonify({
                'status': 'error',
                'message': 'Permisos de administrador requeridos'
            }), 403
        return f(*args, **kwargs)
    return decorated_function

@user_bp.route('/', methods=['GET'])
@login_required
@admin_required
def get_users():
    """Obtener lista de usuarios"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        activo = request.args.get('activo', None, type=str)
        
        query = User.query
        
        # Filtrar por estado activo
        if activo is not None:
            query = query.filter_by(activo=activo.lower() == 'true')
        
        # Paginación
        pagination = query.order_by(User.fecha_creacion.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        users = [{
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'rol': user.rol.value,
            'activo': user.activo,
            'fecha_creacion': user.fecha_creacion.isoformat(),
            'ultimo_acceso': user.ultimo_acceso.isoformat() if user.ultimo_acceso else None
        } for user in pagination.items]
        
        return jsonify({
            'status': 'success',
            'data': users,
            'pagination': {
                'page': pagination.page,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'pages': pagination.pages
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener usuarios: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener usuarios'
        }), 500

@user_bp.route('/<int:user_id>', methods=['GET'])
@login_required
def get_user(user_id):
    """Obtener información de un usuario específico"""
    try:
        # Solo admin puede ver otros usuarios
        if current_user.id != user_id and current_user.rol != RolEnum.ADMIN:
            return jsonify({
                'status': 'error',
                'message': 'No tiene permisos para ver este usuario'
            }), 403
        
        user = User.query.get_or_404(user_id)
        
        return jsonify({
            'status': 'success',
            'data': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'rol': user.rol.value,
                'activo': user.activo,
                'fecha_creacion': user.fecha_creacion.isoformat(),
                'ultimo_acceso': user.ultimo_acceso.isoformat() if user.ultimo_acceso else None
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener usuario: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener usuario'
        }), 500

@user_bp.route('/<int:user_id>', methods=['PUT'])
@login_required
@admin_required
def update_user(user_id):
    """Actualizar información de un usuario"""
    try:
        user = User.query.get_or_404(user_id)
        data = request.get_json()
        
        # Actualizar campos permitidos
        if 'email' in data:
            email = data['email'].strip().lower()
            existing = User.query.filter_by(email=email).first()
            if existing and existing.id != user_id:
                return jsonify({
                    'status': 'error',
                    'message': 'El email ya está en uso'
                }), 409
            user.email = email
        
        if 'rol' in data:
            try:
                user.rol = RolEnum(data['rol'])
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'message': 'Rol inválido'
                }), 400
        
        if 'activo' in data:
            user.activo = bool(data['activo'])
        
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Usuario actualizado exitosamente',
            'data': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'rol': user.rol.value,
                'activo': user.activo
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error al actualizar usuario: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al actualizar usuario'
        }), 500

@user_bp.route('/<int:user_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_user(user_id):
    """Eliminar (desactivar) un usuario"""
    try:
        if user_id == current_user.id:
            return jsonify({
                'status': 'error',
                'message': 'No puede eliminar su propio usuario'
            }), 400
        
        user = User.query.get_or_404(user_id)
        user.activo = False
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Usuario desactivado exitosamente'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error al eliminar usuario: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al eliminar usuario'
        }), 500
