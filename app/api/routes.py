"""
Rutas de API para sincronización con Google Forms
"""
from flask import request, jsonify, current_app
from flask_login import login_required
from app.api import api_bp
from app.api.google_forms_service import GoogleFormsService
from app.modulo.models import SyncLog
from functools import wraps
import threading

# Instancia global del servicio
google_service = GoogleFormsService()

def async_sync(app):
    """Ejecutar sincronización en segundo plano"""
    with app.app_context():
        google_service.sincronizar_voluntarios()

@api_bp.route('/sync/manual', methods=['POST'])
@login_required
def sync_manual():
    """
    Sincronización manual de datos desde Google Forms
    Endpoint para actualizar datos a demanda
    """
    try:
        current_app.logger.info("Iniciando sincronización manual")
        resultado = google_service.sincronizar_voluntarios()
        
        return jsonify(resultado), 200 if resultado['status'] == 'success' else 500
        
    except Exception as e:
        current_app.logger.error(f"Error en sincronización manual: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Error en sincronización: {str(e)}'
        }), 500

@api_bp.route('/sync/auto', methods=['POST'])
@login_required
def sync_auto():
    """
    Iniciar sincronización automática en segundo plano
    No bloquea la respuesta HTTP
    """
    try:
        if not current_app.config.get('AUTO_SYNC_ENABLED', True):
            return jsonify({
                'status': 'error',
                'message': 'Sincronización automática deshabilitada'
            }), 400
        
        # Ejecutar en thread separado
        thread = threading.Thread(
            target=async_sync,
            args=(current_app._get_current_object(),)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'status': 'success',
            'message': 'Sincronización automática iniciada en segundo plano'
        }), 202
        
    except Exception as e:
        current_app.logger.error(f"Error al iniciar sincronización automática: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Error: {str(e)}'
        }), 500

@api_bp.route('/sync/status', methods=['GET'])
@login_required
def sync_status():
    """Obtener estado de la última sincronización"""
    try:
        ultima_sync = SyncLog.query.order_by(SyncLog.fecha_sync.desc()).first()
        
        if not ultima_sync:
            return jsonify({
                'status': 'success',
                'message': 'No hay sincronizaciones registradas',
                'data': None
            }), 200
        
        return jsonify({
            'status': 'success',
            'data': ultima_sync.to_dict()
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener estado: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener estado de sincronización'
        }), 500

@api_bp.route('/sync/historial', methods=['GET'])
@login_required
def sync_historial():
    """Obtener historial de sincronizaciones"""
    try:
        limit = request.args.get('limit', 20, type=int)
        limit = min(limit, 100)  # Máximo 100 registros
        
        historial = google_service.obtener_historial_sync(limit)
        
        return jsonify({
            'status': 'success',
            'total': len(historial),
            'data': historial
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error al obtener historial: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': 'Error al obtener historial'
        }), 500

@api_bp.route('/webhook/google-forms', methods=['POST'])
def webhook_google_forms():
    """
    Webhook para recibir notificaciones de Google Forms
    Permite sincronización en tiempo real cuando se envía el formulario
    """
    try:
        # Validar que la petición viene de Google (implementar según necesidad)
        # Por ahora, aceptamos cualquier petición
        
        data = request.get_json()
        current_app.logger.info(f"Webhook recibido: {data}")
        
        # Iniciar sincronización automática
        thread = threading.Thread(
            target=async_sync,
            args=(current_app._get_current_object(),)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'status': 'success',
            'message': 'Webhook procesado, sincronización iniciada'
        }), 200
        
    except Exception as e:
        current_app.logger.error(f"Error en webhook: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Error: {str(e)}'
        }), 500

@api_bp.route('/test-connection', methods=['GET'])
@login_required
def test_connection():
    """Probar conexión con Google Sheets"""
    try:
        if google_service.conectar():
            return jsonify({
                'status': 'success',
                'message': 'Conexión exitosa con Google Sheets',
                'spreadsheet_id': current_app.config.get('GOOGLE_SPREADSHEET_ID')
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'message': 'No se pudo conectar con Google Sheets'
            }), 500
            
    except Exception as e:
        current_app.logger.error(f"Error al probar conexión: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Error: {str(e)}'
        }), 500

@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check de la API"""
    return jsonify({
        'status': 'success',
        'message': 'API funcionando correctamente',
        'timestamp': SyncLog.query.order_by(SyncLog.fecha_sync.desc()).first().fecha_sync.isoformat() 
                     if SyncLog.query.first() else None
    }), 200
