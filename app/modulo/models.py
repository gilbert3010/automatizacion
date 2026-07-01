"""
Modelos de base de datos para el sistema
"""
from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import enum

class RolEnum(enum.Enum):
    """Roles de usuario"""
    ADMIN = "admin"
    COORDINADOR = "coordinador"
    USUARIO = "usuario"

class CondicionEnum(enum.Enum):
    """Condiciones de voluntarios"""
    ESTUDIANTE = "Estudiante"
    ARQUITECTO = "Arquitecto"
    ING_CIVIL = "Ing. Civil"

class EstadoSolicitudEnum(enum.Enum):
    """Estados de solicitud"""
    PENDIENTE = "Pendiente"
    EN_PROCESO = "En Proceso"
    ASIGNADA = "Asignada"
    COMPLETADA = "Completada"
    CANCELADA = "Cancelada"

class DisponibilidadEnum(enum.Enum):
    """Disponibilidad de voluntarios"""
    DISPONIBLE = "Disponible"
    OCUPADO = "Ocupado"
    NO_DISPONIBLE = "No Disponible"

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(UserMixin, db.Model):
    """Modelo de Usuario"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.Enum(RolEnum), default=RolEnum.USUARIO, nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    ultimo_acceso = db.Column(db.DateTime)
    
    def set_password(self, password):
        """Establecer contraseña hasheada"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verificar contraseña"""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Voluntario(db.Model):
    """Modelo de Voluntario"""
    __tablename__ = 'voluntarios'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre_completo = db.Column(db.String(200), nullable=False, index=True)
    cedula = db.Column(db.String(20), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), nullable=False)
    telefono = db.Column(db.String(20), nullable=False)
    condicion_actual = db.Column(db.Enum(CondicionEnum), nullable=False, index=True)
    anos_experiencia = db.Column(db.Integer, default=0, nullable=False, index=True)
    municipio = db.Column(db.String(100), nullable=False, index=True)
    sector_parroquia = db.Column(db.String(100), nullable=False, index=True)
    disponibilidad = db.Column(db.Enum(DisponibilidadEnum), default=DisponibilidadEnum.DISPONIBLE, nullable=False, index=True)
    especialidades = db.Column(db.Text)  # JSON string con especialidades
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    ultima_actualizacion = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    google_form_timestamp = db.Column(db.DateTime)  # Timestamp del formulario de Google
    activo = db.Column(db.Boolean, default=True, nullable=False)
    
    # Relaciones
    asignaciones = db.relationship('AsignacionVoluntario', back_populates='voluntario', lazy='dynamic')
    
    def to_dict(self):
        """Convertir a diccionario"""
        return {
            'id': self.id,
            'nombre_completo': self.nombre_completo,
            'cedula': self.cedula,
            'email': self.email,
            'telefono': self.telefono,
            'condicion_actual': self.condicion_actual.value if self.condicion_actual else None,
            'anos_experiencia': self.anos_experiencia,
            'municipio': self.municipio,
            'sector_parroquia': self.sector_parroquia,
            'disponibilidad': self.disponibilidad.value if self.disponibilidad else None,
            'especialidades': self.especialidades,
            'fecha_registro': self.fecha_registro.isoformat() if self.fecha_registro else None,
            'activo': self.activo
        }
    
    def __repr__(self):
        return f'<Voluntario {self.nombre_completo}>'

class Solicitud(db.Model):
    """Modelo de Solicitud de Inspección"""
    __tablename__ = 'solicitudes'
    
    id = db.Column(db.Integer, primary_key=True)
    numero_solicitud = db.Column(db.String(50), unique=True, nullable=False, index=True)
    nombre_solicitante = db.Column(db.String(200), nullable=False)
    telefono_solicitante = db.Column(db.String(20), nullable=False)
    email_solicitante = db.Column(db.String(120))
    municipio = db.Column(db.String(100), nullable=False, index=True)
    sector_parroquia = db.Column(db.String(100), nullable=False, index=True)
    direccion = db.Column(db.Text, nullable=False)
    tipo_inspeccion = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.Text, nullable=False)
    estado = db.Column(db.Enum(EstadoSolicitudEnum), default=EstadoSolicitudEnum.PENDIENTE, nullable=False, index=True)
    prioridad = db.Column(db.String(20), default='Media', nullable=False)
    fecha_solicitud = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    fecha_asignacion = db.Column(db.DateTime)
    fecha_completada = db.Column(db.DateTime)
    observaciones = db.Column(db.Text)
    creado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relaciones
    creado_por = db.relationship('User', backref='solicitudes_creadas')
    asignaciones = db.relationship('AsignacionVoluntario', back_populates='solicitud', lazy='dynamic', cascade='all, delete-orphan')
    reportes = db.relationship('Reporte', back_populates='solicitud', lazy='dynamic', cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convertir a diccionario"""
        return {
            'id': self.id,
            'numero_solicitud': self.numero_solicitud,
            'nombre_solicitante': self.nombre_solicitante,
            'telefono_solicitante': self.telefono_solicitante,
            'email_solicitante': self.email_solicitante,
            'municipio': self.municipio,
            'sector_parroquia': self.sector_parroquia,
            'direccion': self.direccion,
            'tipo_inspeccion': self.tipo_inspeccion,
            'descripcion': self.descripcion,
            'estado': self.estado.value if self.estado else None,
            'prioridad': self.prioridad,
            'fecha_solicitud': self.fecha_solicitud.isoformat() if self.fecha_solicitud else None,
            'fecha_asignacion': self.fecha_asignacion.isoformat() if self.fecha_asignacion else None,
            'observaciones': self.observaciones
        }
    
    def __repr__(self):
        return f'<Solicitud {self.numero_solicitud}>'

class AsignacionVoluntario(db.Model):
    """Modelo de Asignación de Voluntarios a Solicitudes"""
    __tablename__ = 'asignaciones'
    
    id = db.Column(db.Integer, primary_key=True)
    solicitud_id = db.Column(db.Integer, db.ForeignKey('solicitudes.id'), nullable=False, index=True)
    voluntario_id = db.Column(db.Integer, db.ForeignKey('voluntarios.id'), nullable=False, index=True)
    fecha_asignacion = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    fecha_inicio = db.Column(db.DateTime)
    fecha_fin = db.Column(db.DateTime)
    estado = db.Column(db.String(50), default='Asignado', nullable=False)
    notas = db.Column(db.Text)
    asignado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relaciones
    solicitud = db.relationship('Solicitud', back_populates='asignaciones')
    voluntario = db.relationship('Voluntario', back_populates='asignaciones')
    asignado_por = db.relationship('User', backref='asignaciones_realizadas')
    
    def to_dict(self):
        """Convertir a diccionario"""
        return {
            'id': self.id,
            'solicitud_id': self.solicitud_id,
            'voluntario_id': self.voluntario_id,
            'voluntario_nombre': self.voluntario.nombre_completo if self.voluntario else None,
            'fecha_asignacion': self.fecha_asignacion.isoformat() if self.fecha_asignacion else None,
            'fecha_inicio': self.fecha_inicio.isoformat() if self.fecha_inicio else None,
            'fecha_fin': self.fecha_fin.isoformat() if self.fecha_fin else None,
            'estado': self.estado,
            'notas': self.notas
        }
    
    def __repr__(self):
        return f'<Asignacion Solicitud:{self.solicitud_id} Voluntario:{self.voluntario_id}>'

class Reporte(db.Model):
    """Modelo de Reporte de Seguimiento"""
    __tablename__ = 'reportes'
    
    id = db.Column(db.Integer, primary_key=True)
    solicitud_id = db.Column(db.Integer, db.ForeignKey('solicitudes.id'), nullable=False, index=True)
    titulo = db.Column(db.String(200), nullable=False)
    descripcion = db.Column(db.Text, nullable=False)
    fecha_reporte = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    creado_por_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relaciones
    solicitud = db.relationship('Solicitud', back_populates='reportes')
    creado_por = db.relationship('User', backref='reportes_creados')
    
    def to_dict(self):
        """Convertir a diccionario"""
        return {
            'id': self.id,
            'solicitud_id': self.solicitud_id,
            'numero_solicitud': self.solicitud.numero_solicitud if self.solicitud else None,
            'titulo': self.titulo,
            'descripcion': self.descripcion,
            'fecha_reporte': self.fecha_reporte.isoformat() if self.fecha_reporte else None,
            'creado_por': self.creado_por.username if self.creado_por else None
        }
    
    def __repr__(self):
        return f'<Reporte {self.titulo}>'

class SyncLog(db.Model):
    """Modelo para registro de sincronizaciones con Google Forms"""
    __tablename__ = 'sync_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    fecha_sync = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    registros_nuevos = db.Column(db.Integer, default=0)
    registros_actualizados = db.Column(db.Integer, default=0)
    registros_error = db.Column(db.Integer, default=0)
    estado = db.Column(db.String(50), nullable=False)
    mensaje = db.Column(db.Text)
    detalles = db.Column(db.Text)  # JSON con detalles de la sincronización
    
    def to_dict(self):
        """Convertir a diccionario"""
        return {
            'id': self.id,
            'fecha_sync': self.fecha_sync.isoformat() if self.fecha_sync else None,
            'registros_nuevos': self.registros_nuevos,
            'registros_actualizados': self.registros_actualizados,
            'registros_error': self.registros_error,
            'estado': self.estado,
            'mensaje': self.mensaje
        }
    
    def __repr__(self):
        return f'<SyncLog {self.fecha_sync}>'
