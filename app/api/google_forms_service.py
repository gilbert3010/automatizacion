"""
Servicio de integración con Google Forms/Sheets
Sincronización en tiempo real de datos de voluntarios
"""
import os
import json
from datetime import datetime
from flask import current_app
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from app import db
from app.modulo.models import Voluntario, SyncLog, CondicionEnum, DisponibilidadEnum

class GoogleFormsService:
    """Servicio para sincronizar datos de Google Forms"""
    
    def __init__(self):
        self.client = None
        self.spreadsheet = None
        self.worksheet = None
    
    def conectar(self):
        """Establecer conexión con Google Sheets"""
        try:
            credentials_file = current_app.config.get('GOOGLE_CREDENTIALS_FILE')
            
            if not os.path.exists(credentials_file):
                current_app.logger.warning(f"Archivo de credenciales no encontrado: {credentials_file}")
                return False
            
            # Definir el alcance de la API
            scope = [
                'https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive'
            ]
            
            # Autenticar
            credentials = ServiceAccountCredentials.from_json_keyfile_name(
                credentials_file, scope
            )
            self.client = gspread.authorize(credentials)
            
            # Abrir la hoja de cálculo
            spreadsheet_id = current_app.config.get('GOOGLE_SPREADSHEET_ID')
            if not spreadsheet_id:
                current_app.logger.warning("GOOGLE_SPREADSHEET_ID no configurado")
                return False
            
            self.spreadsheet = self.client.open_by_key(spreadsheet_id)
            self.worksheet = self.spreadsheet.sheet1  # Primera hoja
            
            current_app.logger.info("Conexión exitosa con Google Sheets")
            return True
            
        except Exception as e:
            current_app.logger.error(f"Error al conectar con Google Sheets: {str(e)}")
            return False
    
    def mapear_condicion(self, valor):
        """Mapear valor del formulario a CondicionEnum"""
        valor_lower = valor.lower().strip()
        
        if 'estudiante' in valor_lower:
            return CondicionEnum.ESTUDIANTE
        elif 'arquitecto' in valor_lower:
            return CondicionEnum.ARQUITECTO
        elif 'civil' in valor_lower or 'ingeniero' in valor_lower:
            return CondicionEnum.ING_CIVIL
        else:
            return CondicionEnum.ESTUDIANTE  # Por defecto
    
    def procesar_fila(self, fila, headers):
        """Procesar una fila del formulario y convertirla a diccionario"""
        try:
            # Crear diccionario con los datos
            data = {}
            for i, header in enumerate(headers):
                if i < len(fila):
                    data[header.lower().strip()] = fila[i]
                else:
                    data[header.lower().strip()] = ''
            
            # Mapear campos del formulario a campos del modelo
            # Ajustar según los nombres reales de las columnas del formulario
            voluntario_data = {
                'timestamp': data.get('marca temporal', data.get('timestamp', '')),
                'nombre_completo': data.get('nombre completo', data.get('nombre', '')),
                'cedula': data.get('cédula', data.get('cedula', data.get('ci', ''))),
                'email': data.get('correo electrónico', data.get('email', data.get('correo', ''))),
                'telefono': data.get('teléfono', data.get('telefono', '')),
                'condicion_actual': data.get('condición actual', data.get('condicion', data.get('profesión', ''))),
                'anos_experiencia': data.get('años de experiencia', data.get('experiencia', '0')),
                'municipio': data.get('municipio', ''),
                'sector_parroquia': data.get('sector/parroquia', data.get('sector', data.get('parroquia', ''))),
                'especialidades': data.get('especialidades', '')
            }
            
            return voluntario_data
            
        except Exception as e:
            current_app.logger.error(f"Error al procesar fila: {str(e)}")
            return None
    
    def sincronizar_voluntarios(self):
        """
        Sincronizar voluntarios desde Google Forms
        Actualiza datos existentes y crea nuevos registros
        """
        registros_nuevos = 0
        registros_actualizados = 0
        registros_error = 0
        detalles = []
        
        try:
            if not self.conectar():
                return {
                    'status': 'error',
                    'message': 'No se pudo conectar con Google Sheets',
                    'registros_nuevos': 0,
                    'registros_actualizados': 0,
                    'registros_error': 0
                }
            
            # Obtener todos los datos
            all_data = self.worksheet.get_all_values()
            
            if len(all_data) < 2:
                return {
                    'status': 'success',
                    'message': 'No hay datos para sincronizar',
                    'registros_nuevos': 0,
                    'registros_actualizados': 0,
                    'registros_error': 0
                }
            
            headers = all_data[0]
            filas = all_data[1:]
            
            current_app.logger.info(f"Procesando {len(filas)} filas del formulario")
            
            for idx, fila in enumerate(filas, start=2):
                try:
                    data = self.procesar_fila(fila, headers)
                    
                    if not data or not data.get('cedula'):
                        registros_error += 1
                        detalles.append(f"Fila {idx}: Datos incompletos o cédula faltante")
                        continue
                    
                    # Buscar si el voluntario ya existe
                    voluntario = Voluntario.query.filter_by(cedula=data['cedula']).first()
                    
                    # Parsear timestamp
                    timestamp = None
                    if data.get('timestamp'):
                        try:
                            # Formato común de Google Forms: "DD/MM/YYYY HH:MM:SS"
                            timestamp = datetime.strptime(data['timestamp'], '%d/%m/%Y %H:%M:%S')
                        except:
                            try:
                                timestamp = datetime.strptime(data['timestamp'], '%m/%d/%Y %H:%M:%S')
                            except:
                                timestamp = datetime.utcnow()
                    
                    if voluntario:
                        # Actualizar solo si el timestamp es más reciente
                        if timestamp and voluntario.google_form_timestamp:
                            if timestamp <= voluntario.google_form_timestamp:
                                continue  # No actualizar si es más antiguo
                        
                        # Actualizar datos
                        voluntario.nombre_completo = data['nombre_completo'] or voluntario.nombre_completo
                        voluntario.email = data['email'] or voluntario.email
                        voluntario.telefono = data['telefono'] or voluntario.telefono
                        
                        if data['condicion_actual']:
                            voluntario.condicion_actual = self.mapear_condicion(data['condicion_actual'])
                        
                        try:
                            voluntario.anos_experiencia = int(data['anos_experiencia']) if data['anos_experiencia'] else 0
                        except:
                            pass
                        
                        voluntario.municipio = data['municipio'] or voluntario.municipio
                        voluntario.sector_parroquia = data['sector_parroquia'] or voluntario.sector_parroquia
                        
                        if data['especialidades']:
                            voluntario.especialidades = json.dumps([data['especialidades']])
                        
                        voluntario.google_form_timestamp = timestamp
                        voluntario.ultima_actualizacion = datetime.utcnow()
                        
                        registros_actualizados += 1
                        detalles.append(f"Fila {idx}: Voluntario {data['cedula']} actualizado")
                        
                    else:
                        # Crear nuevo voluntario
                        if not all([data['nombre_completo'], data['email'], data['telefono'], 
                                   data['condicion_actual'], data['municipio'], data['sector_parroquia']]):
                            registros_error += 1
                            detalles.append(f"Fila {idx}: Faltan campos requeridos")
                            continue
                        
                        nuevo_voluntario = Voluntario(
                            nombre_completo=data['nombre_completo'],
                            cedula=data['cedula'],
                            email=data['email'],
                            telefono=data['telefono'],
                            condicion_actual=self.mapear_condicion(data['condicion_actual']),
                            anos_experiencia=int(data['anos_experiencia']) if data['anos_experiencia'] else 0,
                            municipio=data['municipio'],
                            sector_parroquia=data['sector_parroquia'],
                            disponibilidad=DisponibilidadEnum.DISPONIBLE,
                            especialidades=json.dumps([data['especialidades']]) if data['especialidades'] else None,
                            google_form_timestamp=timestamp,
                            activo=True
                        )
                        
                        db.session.add(nuevo_voluntario)
                        registros_nuevos += 1
                        detalles.append(f"Fila {idx}: Nuevo voluntario {data['cedula']} creado")
                
                except Exception as e:
                    registros_error += 1
                    detalles.append(f"Fila {idx}: Error - {str(e)}")
                    current_app.logger.error(f"Error procesando fila {idx}: {str(e)}")
            
            # Guardar cambios
            db.session.commit()
            
            # Registrar sincronización
            sync_log = SyncLog(
                registros_nuevos=registros_nuevos,
                registros_actualizados=registros_actualizados,
                registros_error=registros_error,
                estado='Exitoso' if registros_error == 0 else 'Parcial',
                mensaje=f'Sincronización completada: {registros_nuevos} nuevos, {registros_actualizados} actualizados, {registros_error} errores',
                detalles=json.dumps(detalles[:100])  # Limitar detalles
            )
            db.session.add(sync_log)
            db.session.commit()
            
            return {
                'status': 'success',
                'message': 'Sincronización completada exitosamente',
                'registros_nuevos': registros_nuevos,
                'registros_actualizados': registros_actualizados,
                'registros_error': registros_error,
                'detalles': detalles[:20]  # Primeros 20 detalles
            }
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Error en sincronización: {str(e)}")
            
            # Registrar error
            sync_log = SyncLog(
                registros_nuevos=registros_nuevos,
                registros_actualizados=registros_actualizados,
                registros_error=registros_error + 1,
                estado='Error',
                mensaje=f'Error en sincronización: {str(e)}',
                detalles=json.dumps(detalles)
            )
            db.session.add(sync_log)
            db.session.commit()
            
            return {
                'status': 'error',
                'message': f'Error en sincronización: {str(e)}',
                'registros_nuevos': registros_nuevos,
                'registros_actualizados': registros_actualizados,
                'registros_error': registros_error + 1
            }
    
    def obtener_historial_sync(self, limit=10):
        """Obtener historial de sincronizaciones"""
        try:
            logs = SyncLog.query.order_by(SyncLog.fecha_sync.desc()).limit(limit).all()
            return [log.to_dict() for log in logs]
        except Exception as e:
            current_app.logger.error(f"Error al obtener historial: {str(e)}")
            return []
