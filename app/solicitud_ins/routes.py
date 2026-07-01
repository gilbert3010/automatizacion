"""
Rutas de gestión de solicitudes de inspección con asignación automática
"""
from flask import request, jsonify, current_app
from flask_login import login_required, current_user
from app.solicitud_ins import solicitud_bp
from app import db
from app.modulo.models import (
    Solicitud, Voluntario, AsignacionVoluntario, Reporte,
    EstadoSolicitudEnum, DisponibilidadEnum, CondicionEnum
)
from datetime import datetime
import uuid

def generar_numero_solicitud():
    """Generar número único de solicitud"""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    unique_id = str(uuid.uuid4())[:8].upper()
    return f"SOL-{timestamp}-{unique_id}"

def asignar_voluntarios_automaticamente(solicitud, num_voluntarios=2):
    """
    Lógica de asignación automática de voluntarios
    Filtra por municipio, sector y disponibilidad
    """
    try:
        # Buscar voluntarios disponibles en el mismo municipio y sector
        voluntarios = Voluntario.query.filter(
            Voluntario.activo == True,
            Voluntario.disponibilidad == DisponibilidadEnum.DISPONIBLE,
            Voluntario.municipio.ilike(f'%{solicitud.municipio}%'),
            Voluntario.sector_parroquia.ilike(f'%{solicitud.sector_parroquia}%')
        ).order_by(
            Voluntario.anos_experiencia.desc(),
            Voluntario.fecha_registro.asc()
        ).limit(num_voluntarios).all()
        
        # Si no hay suficientes en el sector, buscar solo por municipio
        if len(voluntarios) < num_voluntarios:
            voluntarios_adicionales = Voluntario.query.filter(
                Voluntario.activo == True,
                Voluntario.disponibilidad == DisponibilidadEnum.DISPONIBLE,
                Voluntario.municipio.ilike(f'%{solicitud.municipio}%'),
                Voluntario.id.notin_([v.id for v in voluntarios])
            ).order_by(
                Voluntario.anos_experiencia.desc()
            ).limit(num_voluntarios - len(voluntarios)).all()
            
            voluntarios.extend(voluntarios_adicionales)
        
        # Crear asignaciones
        asignaciones_creadas = []
        for voluntario in voluntarios:
            asignacion = AsignacionVoluntario(
                solicitud_id=solicitud.id,
                voluntario_id=voluntario.id,
                asignado_por_id=current_user.id if current_user.is_authenticated else None,
                estado='Asignado'
            )
            db.session.add(asignacion)
            
            # Actualizar disponibilidad del voluntario
            voluntario.disponibilidad = DisponibilidadEnum.OCUPADO
            
            asignaciones_creadas.append(asignacion)
        
        # Actualizar estado de la solicitud
        if asignaciones_creadas:
            solicitud.estado = EstadoSolicitudEnum.ASIGNADA
            solicitud.fecha_asignacion = datetime.utcnow()
        
        db.session.commit()
        
        return asignaciones_creadas
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error en asignación automática: {str(e)}")
        return []

@solicitud_bp.route('/', methods=['GET'])
@login_required
def get_solicitudes():
    """Obtener lista de solicitudes con filtros"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        # Filtros
        estado = request.args.get('estado', None)
        municipio = request.args.get('municipio', None)
        sector = request.args.get('sector', None)
        prioridad = request.args.get('prioridad', None)
        
        query = Solicitud.query
        
        # Aplicar filtros
        if estado:
            try:
                query = query.filter_by(estado=EstadoSolicitudEnum(estado))
            except ValueError:
                return jsonify({
                    'status': 'error',
                    'message': f'Estado inválido. Valores permitidos: {[e.value for e in EstadoSolicitudEnum]}'
                }), 400
        
        if municipio:
            query = query.filter(Solicitud.municipio.ilike(f'%{municipio}%'))
        
        if sector:
            query = query.filter(Solicitud.sector_parroquia.ilike(f'%{sector}%'))
        
        if prioridad:
            query = query.filter_by(prioridad=prioridad)
        
        # Paginación
        pagination = query.order_by(Solicitud.fecha_solicitud.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        solicitudes = []
        for sol in pagination.items:
            data = sol.to_dict()
            # Agregar voluntarios asignados
            data['voluntarios_asignados'] = [
                {
                    'id': asig.voluntario.id,
                    'nombre': asig.voluntario.nombre_completo,
                    'condicion': asig.voluntario.condicion_actual.value
                } for asig in sol.asignaciones.all()
            ]
            solicitudes.append(data)
        
        return jsonify({
            'status': 'success',
            'data': solicitudes,
            'pagination': {
                'page': pagination.page,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'pages': pagination.pages
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener solicitudes: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener solicitudes'
        }), 500

@solicitud_bp.route('/<int:solicitud_id>', methods=['GET'])
@login_required
def get_solicitud(solicitud_id):
    """Obtener información detallada de una solicitud"""
    try:
        solicitud = Solicitud.query.get_or_404(solicitud_id)
        
        data = solicitud.to_dict()
        
        # Agregar asignaciones con detalles
        data['asignaciones'] = [asig.to_dict() for asig in solicitud.asignaciones.all()]
        
        # Agregar reportes
        from app.modulo.models import Reporte
        data['reportes'] = [rep.to_dict() for rep in solicitud.reportes.order_by(Reporte.fecha_reporte.desc()).all()]
        
        return jsonify({
            'status': 'success',
            'data': data
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener solicitud: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener solicitud'
        }), 500

@solicitud_bp.route('/', methods=['POST'])
@login_required
def create_solicitud():
    """
    Crear nueva solicitud con proceso de filtración y asignación automática
    """
    try:
        data = request.get_json()
        
        # Validar campos requeridos
        campos_requeridos = ['nombre_solicitante', 'telefono_solicitante', 'municipio',
                            'sector_parroquia', 'direccion', 'tipo_inspeccion', 'descripcion']
        if not all(k in data for k in campos_requeridos):
            return jsonify({
                'status': 'error',
                'message': f'Faltan campos requeridos: {", ".join(campos_requeridos)}'
            }), 400
        
        # Crear solicitud
        solicitud = Solicitud(
            numero_solicitud=generar_numero_solicitud(),
            nombre_solicitante=data['nombre_solicitante'],
            telefono_solicitante=data['telefono_solicitante'],
            email_solicitante=data.get('email_solicitante'),
            municipio=data['municipio'],
            sector_parroquia=data['sector_parroquia'],
            direccion=data['direccion'],
            tipo_inspeccion=data['tipo_inspeccion'],
            descripcion=data['descripcion'],
            prioridad=data.get('prioridad', 'Media'),
            observaciones=data.get('observaciones'),
            creado_por_id=current_user.id
        )
        
        db.session.add(solicitud)
        db.session.flush()  # Para obtener el ID de la solicitud
        
        # Proceso de asignación automática
        asignar_automaticamente = data.get('asignar_automaticamente', True)
        asignaciones = []
        
        if asignar_automaticamente:
            num_voluntarios = data.get('num_voluntarios', 2)
            asignaciones = asignar_voluntarios_automaticamente(solicitud, num_voluntarios)
        
        db.session.commit()
        
        resultado = solicitud.to_dict()
        resultado['asignaciones'] = [asig.to_dict() for asig in asignaciones]
        resultado['mensaje_asignacion'] = f'{len(asignaciones)} voluntario(s) asignado(s) automáticamente' if asignaciones else 'Sin asignación automática'
        
        return jsonify({
            'status': 'success',
            'message': 'Solicitud creada exitosamente',
            'data': resultado
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error al crear solicitud: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al crear solicitud'
        }), 500

@solicitud_bp.route('/<int:solicitud_id>/asignar', methods=['POST'])
@login_required
def asignar_voluntarios(solicitud_id):
    """Asignar voluntarios manualmente a una solicitud"""
    try:
        solicitud = Solicitud.query.get_or_404(solicitud_id)
        data = request.get_json()
        
        voluntarios_ids = data.get('voluntarios_ids', [])
        if not voluntarios_ids:
            return jsonify({
                'status': 'error',
                'message': 'Debe proporcionar al menos un ID de voluntario'
            }), 400
        
        asignaciones_creadas = []
        
        for vol_id in voluntarios_ids:
            voluntario = Voluntario.query.get(vol_id)
            if not voluntario:
                continue
            
            # Verificar si ya está asignado
            asignacion_existente = AsignacionVoluntario.query.filter_by(
                solicitud_id=solicitud_id,
                voluntario_id=vol_id
            ).first()
            
            if asignacion_existente:
                continue
            
            # Crear asignación
            asignacion = AsignacionVoluntario(
                solicitud_id=solicitud_id,
                voluntario_id=vol_id,
                asignado_por_id=current_user.id,
                estado='Asignado'
            )
            db.session.add(asignacion)
            
            # Actualizar disponibilidad
            voluntario.disponibilidad = DisponibilidadEnum.OCUPADO
            
            asignaciones_creadas.append(asignacion)
        
        # Actualizar estado de solicitud
        if asignaciones_creadas:
            solicitud.estado = EstadoSolicitudEnum.ASIGNADA
            solicitud.fecha_asignacion = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': f'{len(asignaciones_creadas)} voluntario(s) asignado(s) exitosamente',
            'data': [asig.to_dict() for asig in asignaciones_creadas]
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error al asignar voluntarios: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al asignar voluntarios'
        }), 500

@solicitud_bp.route('/<int:solicitud_id>', methods=['PUT'])
@login_required
def update_solicitud(solicitud_id):
    """Actualizar información de una solicitud"""
    try:
        solicitud = Solicitud.query.get_or_404(solicitud_id)
        data = request.get_json()
        
        # Campos actualizables
        campos_actualizables = ['nombre_solicitante', 'telefono_solicitante', 'email_solicitante',
                               'direccion', 'descripcion', 'estado', 'prioridad', 'observaciones']
        
        for campo in campos_actualizables:
            if campo in data:
                if campo == 'estado':
                    try:
                        nuevo_estado = EstadoSolicitudEnum(data[campo])
                        solicitud.estado = nuevo_estado
                        
                        if nuevo_estado == EstadoSolicitudEnum.COMPLETADA:
                            solicitud.fecha_completada = datetime.utcnow()
                            # Liberar voluntarios
                            for asig in solicitud.asignaciones:
                                asig.voluntario.disponibilidad = DisponibilidadEnum.DISPONIBLE
                                asig.fecha_fin = datetime.utcnow()
                                asig.estado = 'Completado'
                    except ValueError:
                        return jsonify({
                            'status': 'error',
                            'message': 'Estado inválido'
                        }), 400
                else:
                    setattr(solicitud, campo, data[campo])
        
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Solicitud actualizada exitosamente',
            'data': solicitud.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error al actualizar solicitud: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al actualizar solicitud'
        }), 500

@solicitud_bp.route('/<int:solicitud_id>/reportes', methods=['POST'])
@login_required
def crear_reporte(solicitud_id):
    """Crear reporte de seguimiento para una solicitud"""
    try:
        solicitud = Solicitud.query.get_or_404(solicitud_id)
        data = request.get_json()
        
        if not all(k in data for k in ['titulo', 'descripcion']):
            return jsonify({
                'status': 'error',
                'message': 'Faltan campos requeridos: titulo, descripcion'
            }), 400
        
        reporte = Reporte(
            solicitud_id=solicitud_id,
            titulo=data['titulo'],
            descripcion=data['descripcion'],
            creado_por_id=current_user.id
        )
        
        db.session.add(reporte)
        
        # Actualizar estado de solicitud si está pendiente
        if solicitud.estado == EstadoSolicitudEnum.PENDIENTE:
            solicitud.estado = EstadoSolicitudEnum.EN_PROCESO
        
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Reporte creado exitosamente',
            'data': reporte.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error al crear reporte: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al crear reporte'
        }), 500

@solicitud_bp.route('/estadisticas', methods=['GET'])
@login_required
def get_estadisticas():
    """Obtener estadísticas de solicitudes"""
    try:
        total = Solicitud.query.count()
        
        # Por estado
        por_estado = {}
        for estado in EstadoSolicitudEnum:
            por_estado[estado.value] = Solicitud.query.filter_by(estado=estado).count()
        
        # Por prioridad
        por_prioridad = db.session.query(
            Solicitud.prioridad,
            db.func.count(Solicitud.id).label('total')
        ).group_by(Solicitud.prioridad).all()
        
        # Por municipio (top 10)
        por_municipio = db.session.query(
            Solicitud.municipio,
            db.func.count(Solicitud.id).label('total')
        ).group_by(Solicitud.municipio).order_by(
            db.text('total DESC')
        ).limit(10).all()
        
        return jsonify({
            'status': 'success',
            'data': {
                'total_solicitudes': total,
                'por_estado': por_estado,
                'por_prioridad': {p[0]: p[1] for p in por_prioridad},
                'top_municipios': [{'municipio': m[0], 'total': m[1]} for m in por_municipio]
            }
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener estadísticas: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener estadísticas'
        }), 500
