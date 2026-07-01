"""
Rutas de gestión de voluntarios con filtración avanzada
"""
from flask import request, jsonify, current_app
from flask_login import login_required
from app.voluntarios import voluntarios_bp
from app import db
from app.modulo.models import Voluntario, AsignacionVoluntario, CondicionEnum, DisponibilidadEnum
from sqlalchemy import and_, or_
import json

@voluntarios_bp.route('/', methods=['GET'])
@login_required
def get_voluntarios():
    """Obtener lista de voluntarios con filtros"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        # Filtros
        condicion = request.args.get('condicion', None)
        anos_experiencia_min = request.args.get('anos_experiencia_min', None, type=int)
        anos_experiencia_max = request.args.get('anos_experiencia_max', None, type=int)
        municipio = request.args.get('municipio', None)
        sector = request.args.get('sector', None)
        disponibilidad = request.args.get('disponibilidad', None)
        activo = request.args.get('activo', 'true')
        
        query = Voluntario.query
        
        # Aplicar filtros
        if activo:
            query = query.filter_by(activo=activo.lower() == 'true')
        
        if condicion:
            try:
                query = query.filter_by(condicion_actual=CondicionEnum(condicion))
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'message': f'Condición inválida. Valores permitidos: {[e.value for e in CondicionEnum]}'
                }), 400
        
        if anos_experiencia_min is not None:
            query = query.filter(Voluntario.anos_experiencia >= anos_experiencia_min)
        
        if anos_experiencia_max is not None:
            query = query.filter(Voluntario.anos_experiencia <= anos_experiencia_max)
        
        if municipio:
            query = query.filter(Voluntario.municipio.ilike(f'%{municipio}%'))
        
        if sector:
            query = query.filter(Voluntario.sector_parroquia.ilike(f'%{sector}%'))
        
        if disponibilidad:
            try:
                query = query.filter_by(disponibilidad=DisponibilidadEnum(disponibilidad))
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'message': f'Disponibilidad inválida. Valores permitidos: {[e.value for e in DisponibilidadEnum]}'
                }), 400
        
        # Paginación
        pagination = query.order_by(Voluntario.fecha_registro.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        voluntarios = [vol.to_dict() for vol in pagination.items]
        
        return jsonify({
            'status': 'success',
            'data': voluntarios,
            'pagination': {
                'page': pagination.page,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'pages': pagination.pages
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener voluntarios: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener voluntarios'
        }), 500

@voluntarios_bp.route('/filtrar', methods=['POST'])
@login_required
def filtrar_voluntarios():
    """
    Filtración avanzada de voluntarios para asignación de solicitudes
    Filtra por condición, años de experiencia, municipio y disponibilidad
    """
    try:
        data = request.get_json()
        
        # Parámetros de filtración
        condiciones = data.get('condiciones', [])  # Lista de condiciones aceptadas
        anos_experiencia_min = data.get('anos_experiencia_min', 0)
        municipio = data.get('municipio', None)
        sector = data.get('sector', None)
        solo_disponibles = data.get('solo_disponibles', True)
        
        query = Voluntario.query.filter_by(activo=True)
        
        # Filtrar por condiciones (Estudiante, Arquitecto, Ing. Civil)
        if condiciones:
            condiciones_enum = []
            for cond in condiciones:
                try:
                    condiciones_enum.append(CondicionEnum(cond))
                except ValueError:
                    pass
            if condiciones_enum:
                query = query.filter(Voluntario.condicion_actual.in_(condiciones_enum))
        
        # Filtrar por años de experiencia
        if anos_experiencia_min > 0:
            query = query.filter(Voluntario.anos_experiencia >= anos_experiencia_min)
        
        # Filtrar por municipio
        if municipio:
            query = query.filter(Voluntario.municipio.ilike(f'%{municipio}%'))
        
        # Filtrar por sector/parroquia
        if sector:
            query = query.filter(Voluntario.sector_parroquia.ilike(f'%{sector}%'))
        
        # Filtrar solo disponibles
        if solo_disponibles:
            query = query.filter_by(disponibilidad=DisponibilidadEnum.DISPONIBLE)
        
        # Ordenar por años de experiencia (descendente) y fecha de registro
        voluntarios = query.order_by(
            Voluntario.anos_experiencia.desc(),
            Voluntario.fecha_registro.asc()
        ).all()
        
        resultado = {
            'status': 'success',
            'total_encontrados': len(voluntarios),
            'criterios_aplicados': {
                'condiciones': condiciones,
                'anos_experiencia_min': anos_experiencia_min,
                'municipio': municipio,
                'sector': sector,
                'solo_disponibles': solo_disponibles
            },
            'voluntarios': [vol.to_dict() for vol in voluntarios]
        }
        
        return jsonify(resultado), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al filtrar voluntarios: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al filtrar voluntarios'
        }), 500

@voluntarios_bp.route('/<int:voluntario_id>', methods=['GET'])
@login_required
def get_voluntario(voluntario_id):
    """Obtener información detallada de un voluntario"""
    try:
        voluntario = Voluntario.query.get_or_404(voluntario_id)
        
        # Incluir historial de asignaciones
        asignaciones = [{
            'id': asig.id,
            'solicitud_numero': asig.solicitud.numero_solicitud if asig.solicitud else None,
            'fecha_asignacion': asig.fecha_asignacion.isoformat() if asig.fecha_asignacion else None,
            'fecha_inicio': asig.fecha_inicio.isoformat() if asig.fecha_inicio else None,
            'fecha_fin': asig.fecha_fin.isoformat() if asig.fecha_fin else None,
            'estado': asig.estado
        } for asig in voluntario.asignaciones.order_by(AsignacionVoluntario.fecha_asignacion.desc()).limit(10)]
        
        data = voluntario.to_dict()
        data['asignaciones_recientes'] = asignaciones
        data['total_asignaciones'] = voluntario.asignaciones.count()
        
        return jsonify({
            'status': 'success',
            'data': data
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener voluntario: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener voluntario'
        }), 500

@voluntarios_bp.route('/', methods=['POST'])
@login_required
def create_voluntario():
    """Crear nuevo voluntario manualmente"""
    try:
        data = request.get_json()
        
        # Validar campos requeridos
        campos_requeridos = ['nombre_completo', 'cedula', 'email', 'telefono', 
                            'condicion_actual', 'municipio', 'sector_parroquia']
        if not all(k in data for k in campos_requeridos):
            return jsonify({
                'status': 'error',
                'message': f'Faltan campos requeridos: {", ".join(campos_requeridos)}'
            }), 400
        
        # Verificar si ya existe por cédula
        if Voluntario.query.filter_by(cedula=data['cedula']).first():
            return jsonify({
                'status': 'error',
                'message': 'Ya existe un voluntario con esta cédula'
            }), 409
        
        # Validar condición
        try:
            condicion = CondicionEnum(data['condicion_actual'])
        except ValueError:
            return jsonify({
                'status': 'error',
                'message': f'Condición inválida. Valores permitidos: {[e.value for e in CondicionEnum]}'
            }), 400
        
        # Crear voluntario
        voluntario = Voluntario(
            nombre_completo=data['nombre_completo'],
            cedula=data['cedula'],
            email=data['email'],
            telefono=data['telefono'],
            condicion_actual=condicion,
            anos_experiencia=data.get('anos_experiencia', 0),
            municipio=data['municipio'],
            sector_parroquia=data['sector_parroquia'],
            disponibilidad=DisponibilidadEnum(data.get('disponibilidad', 'Disponible')),
            especialidades=json.dumps(data.get('especialidades', [])) if data.get('especialidades') else None
        )
        
        db.session.add(voluntario)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Voluntario creado exitosamente',
            'data': voluntario.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error al crear voluntario: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al crear voluntario'
        }), 500

@voluntarios_bp.route('/<int:voluntario_id>', methods=['PUT'])
@login_required
def update_voluntario(voluntario_id):
    """Actualizar información de un voluntario"""
    try:
        voluntario = Voluntario.query.get_or_404(voluntario_id)
        data = request.get_json()
        
        # Actualizar campos permitidos
        campos_actualizables = ['nombre_completo', 'email', 'telefono', 'condicion_actual',
                               'anos_experiencia', 'municipio', 'sector_parroquia', 
                               'disponibilidad', 'especialidades', 'activo']
        
        for campo in campos_actualizables:
            if campo in data:
                if campo == 'condicion_actual':
                    try:
                        setattr(voluntario, campo, CondicionEnum(data[campo]))
                    except ValueError:
                        return jsonify({
                            'status': 'error',
                            'message': f'Condición inválida'
                        }), 400
                elif campo == 'disponibilidad':
                    try:
                        setattr(voluntario, campo, DisponibilidadEnum(data[campo]))
                    except ValueError:
                        return jsonify({
                            'status': 'error',
                            'message': f'Disponibilidad inválida'
                        }), 400
                elif campo == 'especialidades':
                    setattr(voluntario, campo, json.dumps(data[campo]) if data[campo] else None)
                else:
                    setattr(voluntario, campo, data[campo])
        
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Voluntario actualizado exitosamente',
            'data': voluntario.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error al actualizar voluntario: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al actualizar voluntario'
        }), 500

@voluntarios_bp.route('/<int:voluntario_id>', methods=['DELETE'])
@login_required
def delete_voluntario(voluntario_id):
    """Desactivar un voluntario"""
    try:
        voluntario = Voluntario.query.get_or_404(voluntario_id)
        voluntario.activo = False
        voluntario.disponibilidad = DisponibilidadEnum.NO_DISPONIBLE
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Voluntario desactivado exitosamente'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error al eliminar voluntario: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al eliminar voluntario'
        }), 500

@voluntarios_bp.route('/estadisticas', methods=['GET'])
@login_required
def get_estadisticas():
    """Obtener estadísticas de voluntarios"""
    try:
        total = Voluntario.query.filter_by(activo=True).count()
        
        # Por condición
        por_condicion = {}
        for cond in CondicionEnum:
            por_condicion[cond.value] = Voluntario.query.filter_by(
                activo=True, condicion_actual=cond
            ).count()
        
        # Por disponibilidad
        por_disponibilidad = {}
        for disp in DisponibilidadEnum:
            por_disponibilidad[disp.value] = Voluntario.query.filter_by(
                activo=True, disponibilidad=disp
            ).count()
        
        # Por municipio (top 10)
        municipios = db.session.query(
            Voluntario.municipio, 
            db.func.count(Voluntario.id).label('total')
        ).filter_by(activo=True).group_by(Voluntario.municipio).order_by(
            db.text('total DESC')
        ).limit(10).all()
        
        return jsonify({
            'status': 'success',
            'data': {
                'total_voluntarios': total,
                'por_condicion': por_condicion,
                'por_disponibilidad': por_disponibilidad,
                'top_municipios': [{'municipio': m[0], 'total': m[1]} for m in municipios]
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener estadísticas: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener estadísticas'
        }), 500
