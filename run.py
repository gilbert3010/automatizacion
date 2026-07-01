"""
Punto de entrada principal de la aplicación
"""
from app import create_app, db
from app.modulo.models import User, Voluntario, Solicitud, AsignacionVoluntario, Reporte, SyncLog
import os

# Crear la aplicación
app = create_app()

# Shell context para facilitar el trabajo en consola
@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Voluntario': Voluntario,
        'Solicitud': Solicitud,
        'AsignacionVoluntario': AsignacionVoluntario,
        'Reporte': Reporte,
        'SyncLog': SyncLog
    }

# Comando CLI para crear usuario administrador
@app.cli.command()
def create_admin():
    """Crear usuario administrador"""
    from app.modulo.models import RolEnum
    
    username = input("Nombre de usuario: ")
    email = input("Email: ")
    password = input("Contraseña: ")
    
    # Verificar si ya existe
    if User.query.filter_by(username=username).first():
        print(f"Error: El usuario '{username}' ya existe")
        return
    
    if User.query.filter_by(email=email).first():
        print(f"Error: El email '{email}' ya está registrado")
        return
    
    # Crear usuario admin
    admin = User(
        username=username,
        email=email,
        rol=RolEnum.ADMIN,
        activo=True
    )
    admin.set_password(password)
    
    db.session.add(admin)
    db.session.commit()
    
    print(f"✓ Usuario administrador '{username}' creado exitosamente")

# Comando CLI para inicializar la base de datos
@app.cli.command()
def init_db():
    """Inicializar la base de datos"""
    db.create_all()
    print("✓ Base de datos inicializada")

# Comando CLI para sincronizar con Google Forms
@app.cli.command()
def sync_google():
    """Sincronizar datos desde Google Forms"""
    from app.api.google_forms_service import GoogleFormsService
    
    service = GoogleFormsService()
    print("Iniciando sincronización con Google Forms...")
    resultado = service.sincronizar_voluntarios()
    
    print(f"\nResultado de la sincronización:")
    print(f"  - Nuevos: {resultado['registros_nuevos']}")
    print(f"  - Actualizados: {resultado['registros_actualizados']}")
    print(f"  - Errores: {resultado['registros_error']}")
    print(f"  - Estado: {resultado['status']}")
    print(f"  - Mensaje: {resultado['message']}")

if __name__ == '__main__':
    # Obtener puerto del entorno o usar 5000 por defecto
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV', 'development') == 'development'
    
    app.run(host='0.0.0.0', port=port, debug=debug)
