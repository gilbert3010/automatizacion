# Sistema de Gestión de Voluntarios - MVP

Sistema automatizado en Python con Flask para la gestión de voluntarios y solicitudes de inspección, con integración en tiempo real con Google Forms.

## 🚀 Características Principales

### 1. Gestión de Voluntarios
- ✅ Filtración automática por condición (Estudiante, Arquitecto, Ing. Civil)
- ✅ Filtración por años de experiencia
- ✅ Filtración por municipio y sector/parroquia
- ✅ Gestión de disponibilidad en tiempo real
- ✅ Historial de asignaciones

### 2. Gestión de Solicitudes
- ✅ Creación de solicitudes de inspección
- ✅ Asignación automática de voluntarios según criterios
- ✅ Filtración inteligente por ubicación y disponibilidad
- ✅ Sistema de estados (Pendiente, En Proceso, Asignada, Completada, Cancelada)
- ✅ Gestión de prioridades

### 3. Integración con Google Forms
- ✅ Sincronización automática de datos
- ✅ Actualización en tiempo real
- ✅ Webhook para notificaciones instantáneas
- ✅ Historial de sincronizaciones
- ✅ Manejo de errores y logs detallados

### 4. Sistema de Reportes
- ✅ Reportes de seguimiento por solicitud
- ✅ Estadísticas de voluntarios y solicitudes
- ✅ Historial completo de actividades

### 5. Autenticación y Seguridad
- ✅ Sistema de usuarios con roles (Admin, Coordinador, Usuario)
- ✅ Autenticación segura con contraseñas hasheadas
- ✅ Control de acceso basado en roles
- ✅ Validaciones de seguridad

## 📋 Requisitos Previos

- Python 3.11+
- Docker y Docker Compose (opcional)
- Cuenta de Google Cloud con API habilitada
- PostgreSQL (opcional, usa SQLite por defecto)

## 🛠️ Instalación

### Opción 1: Instalación Local

1. **Clonar el repositorio**
```bash
cd automatizacion
```

2. **Crear entorno virtual**
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. **Instalar dependencias**
```bash
pip install -r requirements.txt
```

4. **Configurar variables de entorno**
```bash
copy .env.example .env
# Editar .env con tus configuraciones
```

5. **Configurar Google API**
   - Crear proyecto en Google Cloud Console
   - Habilitar Google Sheets API y Google Drive API
   - Crear credenciales de cuenta de servicio
   - Descargar archivo JSON y guardarlo como `credentials.json`
   - Compartir la hoja de cálculo con el email de la cuenta de servicio

6. **Inicializar base de datos**
```bash
flask init-db
```

7. **Crear usuario administrador**
```bash
flask create-admin
```

8. **Ejecutar la aplicación**
```bash
python run.py
```

### Opción 2: Docker

1. **Configurar variables de entorno**
```bash
copy .env.example .env
# Editar .env con tus configuraciones
```

2. **Construir y ejecutar con Docker Compose**
```bash
docker-compose up -d
```

3. **Crear usuario administrador**
```bash
docker-compose exec web flask create-admin
```

## 📚 Uso de la API

### Autenticación

**Registrar usuario**
```bash
POST /auth/register
Content-Type: application/json

{
  "username": "usuario",
  "email": "usuario@example.com",
  "password": "Password123"
}
```

**Iniciar sesión**
```bash
POST /auth/login
Content-Type: application/json

{
  "username": "usuario",
  "password": "Password123"
}
```

### Voluntarios

**Listar voluntarios con filtros**
```bash
GET /voluntarios/?condicion=Arquitecto&anos_experiencia_min=5&municipio=Caracas
```

**Filtración avanzada**
```bash
POST /voluntarios/filtrar
Content-Type: application/json

{
  "condiciones": ["Arquitecto", "Ing. Civil"],
  "anos_experiencia_min": 3,
  "municipio": "Caracas",
  "sector": "El Valle",
  "solo_disponibles": true
}
```

**Crear voluntario**
```bash
POST /voluntarios/
Content-Type: application/json

{
  "nombre_completo": "Juan Pérez",
  "cedula": "12345678",
  "email": "juan@example.com",
  "telefono": "04121234567",
  "condicion_actual": "Arquitecto",
  "anos_experiencia": 5,
  "municipio": "Caracas",
  "sector_parroquia": "El Valle"
}
```

### Solicitudes

**Crear solicitud con asignación automática**
```bash
POST /solicitudes/
Content-Type: application/json

{
  "nombre_solicitante": "María González",
  "telefono_solicitante": "04141234567",
  "municipio": "Caracas",
  "sector_parroquia": "El Valle",
  "direccion": "Calle Principal, Casa 123",
  "tipo_inspeccion": "Estructural",
  "descripcion": "Revisión de grietas en paredes",
  "prioridad": "Alta",
  "asignar_automaticamente": true,
  "num_voluntarios": 2
}
```

**Crear reporte de seguimiento**
```bash
POST /solicitudes/{id}/reportes
Content-Type: application/json

{
  "titulo": "Inspección inicial completada",
  "descripcion": "Se realizó inspección visual. Se detectaron grietas menores..."
}
```

### Sincronización con Google Forms

**Sincronización manual**
```bash
POST /api/sync/manual
```

**Sincronización automática (en segundo plano)**
```bash
POST /api/sync/auto
```

**Ver estado de sincronización**
```bash
GET /api/sync/status
```

**Ver historial de sincronizaciones**
```bash
GET /api/sync/historial?limit=20
```

**Probar conexión con Google Sheets**
```bash
GET /api/test-connection
```

## 🔧 Configuración de Google Forms

### Estructura del Formulario

El formulario de Google debe tener las siguientes columnas (ajustar nombres en `google_forms_service.py` si difieren):

1. **Marca temporal** - Automático de Google Forms
2. **Nombre completo** - Texto
3. **Cédula** - Texto
4. **Correo electrónico** - Email
5. **Teléfono** - Texto
6. **Condición actual** - Opción múltiple (Estudiante, Arquitecto, Ing. Civil)
7. **Años de experiencia** - Número
8. **Municipio** - Texto
9. **Sector/Parroquia** - Texto
10. **Especialidades** - Texto (opcional)

### Configurar Webhook (Opcional)

Para sincronización en tiempo real:

1. Ir a Google Apps Script en el formulario
2. Crear trigger "On form submit"
3. Configurar para llamar al endpoint `/api/webhook/google-forms`

## 📊 Estructura del Proyecto

```
automatizacion/
├── app/
│   ├── __init__.py              # Inicialización de Flask
│   ├── auth/                    # Módulo de autenticación
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── user/                    # Módulo de usuarios
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── voluntarios/             # Módulo de voluntarios
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── solicitud_ins/           # Módulo de solicitudes
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── api/                     # API de integración
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── google_forms_service.py
│   ├── modulo/                  # Modelos de datos
│   │   ├── __init__.py
│   │   └── models.py
│   ├── templates/               # Templates HTML
│   └── static/                  # Archivos estáticos
├── config/
│   ├── __init__.py
│   └── config.py                # Configuración
├── logs/                        # Logs de la aplicación
├── tests/                       # Tests unitarios
├── .env.example                 # Ejemplo de variables de entorno
├── .gitignore
├── docker-compose.yml           # Configuración Docker
├── Dockerfile                   # Imagen Docker
├── requirements.txt             # Dependencias Python
├── run.py                       # Punto de entrada
└── README.md                    # Este archivo
```

## 🔒 Seguridad

- ✅ Contraseñas hasheadas con Werkzeug
- ✅ Validación de entrada en todos los endpoints
- ✅ Control de acceso basado en roles
- ✅ Protección CSRF en formularios
- ✅ CORS configurado
- ✅ Variables sensibles en archivo .env

## 📝 Comandos CLI

```bash
# Inicializar base de datos
flask init-db

# Crear usuario administrador
flask create-admin

# Sincronizar con Google Forms
flask sync-google

# Ejecutar shell interactivo
flask shell
```

## 🐛 Troubleshooting

### Error de conexión con Google Sheets
- Verificar que `credentials.json` existe y es válido
- Verificar que la hoja está compartida con la cuenta de servicio
- Verificar que `GOOGLE_SPREADSHEET_ID` está configurado correctamente

### Error de base de datos
- Ejecutar `flask init-db` para crear las tablas
- Verificar permisos de escritura en el directorio

### Puerto en uso
- Cambiar el puerto en `.env` o usar variable de entorno `PORT`

## 📈 Próximas Mejoras

- [ ] Dashboard web con gráficos
- [ ] Notificaciones por email/SMS
- [ ] Exportación de reportes en PDF
- [ ] App móvil
- [ ] Sistema de calificación de voluntarios
- [ ] Integración con más plataformas

## 👥 Contribución

Este es un proyecto MVP. Para contribuir:

1. Fork el proyecto
2. Crear rama de feature (`git checkout -b feature/AmazingFeature`)
3. Commit cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abrir Pull Request

## 📄 Licencia

Este proyecto es de código abierto y está disponible bajo la licencia MIT.

## 📞 Soporte

Para reportar bugs o solicitar features, crear un issue en el repositorio.

---

**Desarrollado con ❤️ para la gestión eficiente de voluntarios**
