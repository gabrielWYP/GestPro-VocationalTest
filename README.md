# Test de Orientación Vocacional

Una aplicación web enterprise para orientación vocacional que ayuda a usuarios a descubrir su carrera ideal mediante el test RIASEC, predicción de afinidad con profesiones y sistema de asesoría profesional integrado.

## ✨ Características Principales

### 🔐 Autenticación y Sesiones
- Registro de nuevos usuarios con validación de datos
- Login seguro con sesiones persistentes
- Control de acceso mediante autenticación de sesión
- Logout con limpieza de sesión
- Verificación de estado de sesión en tiempo real

### 📋 Test de Orientación Vocacional (RIASEC)
- Test basado en el modelo **RIASEC** (Realista, Investigador, Artístico, Social, Empresario, Convencional)
- Múltiples preguntas (afirmaciones) para evaluación integral
- Obtención progresiva de puntuaciones en las 6 dimensiones
- Sistema de guardado de respuestas en tiempo real
- Reset de test para permitir múltiples intentos
- Validación de completitud antes de envío
- Visualización del estado/progreso del test

### 🎯 Predicción Inteligente de Carreras
- Cálculo automático del perfil RIASEC del usuario
- Motor de predicción que sugiere carreras afines basado en:
  - Similitud de coseno del perfil del usuario con el modelo de ocupaciones (basado en O*NET)
  - Top 5 de ocupaciones más afines, con carreras asociadas (incluye carreras peruanas)
  - Modelo de ocupaciones cacheado en memoria para evitar consultas repetidas
- Retorna ocupación más afín con puntuación de similitud
- Lista completa de carreras sugeridas ordenadas por relevancia
- Exposición del perfil RIASEC del usuario

### 📚 Gestión de Carreras Profesionales
- Catálogo de carreras dinámico, almacenado en Oracle Autonomous DB
- Paginación del catálogo (12 carreras por página, máximo 50 por request)
- Detalle de carrera con skills y tareas asociadas
- Imágenes por carrera: assets locales (SVG) con respaldo vía Object Storage de OCI
- Cache en memoria de consultas frecuentes, con endpoint para limpiarlo
- Perfiles RIASEC por carrera para matching
- API para consulta de carreras disponibles

### 👨‍💼 Sistema de Asesoría Profesional
- Agendamiento de asesorías con profesionales
- Consulta de horarios disponibles
- Prevención de conflictos de horarios (double booking)
- Confirmación de reservas
- Integración con calendar backend

### 📊 Análisis y Datos
- Almacenamiento de resultados de tests por usuario
- Historial de asesorías agendadas
- Seguimiento de progreso del usuario
- Base de datos persistente para auditoría

### 🧩 Funcionalidades Adicionales
- **Encuestas NPS**: medición de satisfacción (Net Promoter Score) con control de elegibilidad y tiempo acumulado de uso
- **Visitas y analítica**: registro de visitas anónimas (visitor_id) y estadísticas por página
- **Upload de imágenes**: subida a Oracle Cloud Object Storage, individual o múltiple

### 📱 Interfaz de Usuario
- Frontend responsivo (Desktop y Mobile)
- Plantillas HTML modernas
- Estilos CSS profesionales
- Experiencia interactiva e intuitiva

## 🏗️ Arquitectura Técnica

### Stack Tecnológico
- **Backend**: Flask (Python 3.10)
- **Base de Datos**: SQLite (desarrollo) / Oracle Autonomous DB (producción)
- **Server**: Gunicorn (4 workers, 2 threads, con `--preload`)
- **Frontend**: HTML5, CSS3, JavaScript vanilla
- **Deployment**: Docker + GitHub Actions (GHCR) + K3s

### Estructura del Proyecto

```
GestPro-VocationalTest/
├── backend/
│   ├── app.py                         # Punto de entrada Flask (WhiteNoise en producción)
│   ├── config.py                      # Configuración centralizada
│   ├── requirements.txt               # Dependencias Python
│   │
│   ├── controllers/                   # Lógica de request/response HTTP
│   │   ├── auth_controller.py        # Registro, login, sesiones
│   │   ├── test_controller.py        # Test RIASEC
│   │   ├── predictions_controller.py # Predicción de carreras
│   │   ├── advisory_controller.py    # Asesorías
│   │   ├── career_controller.py      # Gestión de carreras
│   │   ├── nps_controller.py         # Encuestas NPS
│   │   ├── upload_controller.py      # Upload de imágenes a OCI
│   │   └── visits_controller.py      # Registro de visitas
│   │
│   ├── services/                      # Lógica de negocio
│   │   ├── auth_service.py           # Autenticación
│   │   ├── test_service.py           # Procesamiento del test
│   │   ├── predictions_service.py    # Motor de predicción RIASEC
│   │   ├── advisory_service.py       # Gestión de asesorías
│   │   ├── career_service.py         # Datos de carreras
│   │   ├── model_service.py          # Utilidades de matching
│   │   ├── nps_service.py            # Encuestas NPS
│   │   ├── upload_service.py         # Upload a OCI
│   │   └── visits_service.py         # Visitas y analítica
│   │
│   ├── routes/                        # Enrutamiento y blueprints
│   │   ├── api_routes.py             # Endpoints JSON (/api/*)
│   │   ├── health_routes.py          # Health checks (/health, /ready)
│   │   └── page_routes.py            # Páginas HTML
│   │
│   ├── db/
│   │   ├── db_config.py              # Conexión Oracle (pool, thin mode)
│   │   └── migrations/               # Migraciones de BD
│   │
│   └── utils/                         # Utilidades
│       ├── errors.py                 # Clases de error personalizadas
│       └── validators.py             # Validadores de datos
│
├── frontend/
│   ├── templates/                     # Plantillas HTML Jinja2
│   │   ├── index.html                # Página de bienvenida
│   │   ├── login.html                # Formulario de login
│   │   ├── register.html             # Formulario de registro
│   │   ├── test.html                 # Interfaz del test RIASEC
│   │   ├── test-intro.html           # Introducción al test
│   │   ├── predicciones.html         # Resultados y predicciones
│   │   ├── careers.html              # Catálogo de carreras
│   │   ├── career-detail.html        # Detalle de carrera
│   │   ├── advisory.html             # Sistema de asesorías
│   │   ├── upload.html               # Upload de imágenes
│   │   ├── riasec.html               # Explicación del modelo RIASEC
│   │   ├── nps-modal.html            # Encuesta NPS (modal)
│   │   └── top-occupations-example.html # Ejemplo de top ocupaciones
│   │
│   └── static/                        # Archivos estáticos
│       ├── css/                       # Estilos
│       ├── js/                        # Scripts del cliente
│       └── images/                    # Recursos visuales (SVG locales)
│
├── scripts/
│   ├── install.sh                    # Script de instalación
│   ├── manage.sh                     # Script de gestión
│   └── view_images.py                # Utilidad de imágenes
│
├── .github/
│   └── workflows/
│       └── docker-push-ghcr.yml      # CI/CD: build multi-arch, push GHCR, deploy K3s
│
├── Dockerfile                         # Imagen Docker (Gunicorn --preload, usuario no-root)
├── TECHNICAL.md                      # Documentación técnica
├── BACKEND_STRUCTURE.md              # Detalle de estructura
└── .dockerignore                     # Exclusiones para el build Docker
```

## 🚀 Instalación y Ejecución

### Opción 1: Con Docker

```bash
cd GestPro-VocationalTest
docker build -t vocational-test .
docker run -p 8000:8000 vocational-test
```

La aplicación estará disponible en `http://localhost:8000`

### Opción 2: Ejecución Local

```bash
cd GestPro-VocationalTest
pip install -r backend/requirements.txt
cd backend
python app.py
```

Accede a:
- `http://localhost:5000` (modo desarrollo con hot-reload)
- `http://localhost:8000` (modo producción)

> 💡 Las funcionalidades que usan base de datos (autenticación, carreras, predicciones) requieren las variables de entorno de la sección [Configuración](#configuración), en particular `ORACLE_CONNECTION_STRING`.

## 📊 Endpoints API

### Autenticación
- `POST /api/auth/register` - Registrar nuevo usuario
- `POST /api/auth/login` - Iniciar sesión
- `GET /api/auth/check-session` - Verificar sesión activa
- `GET /api/auth/profile` - Obtener perfil de usuario
- `POST /api/auth/logout` - Cerrar sesión

### Test RIASEC
- `GET /api/test-questions` - Obtener preguntas del test
- `POST /api/test-submit` - Enviar respuestas del test
- `GET /api/test-status` - Obtener estado actual del test
- `POST /api/save-answers` - Guardar respuestas parcialmente
- `POST /api/reset-test` - Reiniciar el test

### Predicciones
- `POST /api/predict-careers` - Predecir carreras afines basado en perfil RIASEC
- `GET /api/occupations` - Obtener ocupaciones del modelo

### Carreras
- `GET /api/careers/list?page=1&per_page=12` - Catálogo paginado (máx. 50 por página)
- `GET /api/careers/all` - Todas las carreras con skills y tareas
- `GET /api/careers/<id>/detail` - Detalle de una carrera
- `GET /api/careers/<id>` - Datos básicos de una carrera
- `POST /api/careers/clear-cache` - Limpiar cache en memoria

### Asesorías
- `GET /api/advisors` - Obtener asesores disponibles
- `GET /api/available-times` - Obtener horarios disponibles
- `GET /api/booked-slots` - Obtener horarios ya reservados
- `POST /api/advisory-submit` - Agendar asesoría
- `GET /api/advisory/my-bookings` - Asesorías del usuario actual
- `DELETE /api/advisory/<booking_id>` - Cancelar asesoría

### Visitas
- `POST /api/visits/register` - Registrar una visita anónima
- `GET /api/visits/info` - Información del visitante
- `GET /api/visits/statistics` - Estadísticas de visitas

### Upload de Imágenes
- `POST /api/upload/image` - Subir una imagen a Object Storage (OCI)
- `POST /api/upload/images` - Subir múltiples imágenes
- `GET /api/image/proxy` - Servir imágenes de OCI a través del backend (evita CORS)

### Encuestas NPS
- `GET /api/nps/check` - Verificar elegibilidad para la encuesta
- `POST /api/nps/update-time` - Actualizar tiempo acumulado de uso
- `POST /api/nps/submit` - Enviar respuesta NPS
- `GET /api/nps/status` - Estado de encuestas del usuario

### Health Checks
- `GET /health` - Estado del servicio
- `GET /ready` - Readiness check

## 🔒 Seguridad

- ✅ Autenticación basada en sesiones con cookies HTTP-only (expiración de 24 h)
- ✅ Validación de entrada en registro/login y endpoints principales
- ✅ Control de acceso mediante autenticación de sesión
- ✅ Dockerfile con usuario no-root
- ✅ Environment variables para secretos (no hardcodeados)
- ✅ Secret key para sesiones
- ✅ WhiteNoise para servir archivos estáticos en producción
- ✅ Proxy de imágenes en backend para acceder a Object Storage (OCI) sin CORS

## ⚙️ Configuración

### Variables de Entorno Requeridas (Producción)
```env
FLASK_ENV=production
ORACLE_USER=<usuario_autonomousdb>
ORACLE_PASSWORD=<contraseña>
ORACLE_CONNECTION_STRING=<connection_string>
SECRET_KEY=<clave_secreta_sesiones>
APP_MODE=PRODUCTION
DATABASE_PATH=<ruta_base_datos_sqlite>
OCI_PREAUTH_URL=<url_escritura_object_storage>
OCI_PREAUTH_URL_READ=<url_lectura_object_storage>
```

### En desarrollo
El proyecto usa `.env` local con valores de ejemplo

## 📦 Requisitos

### Con Docker
- Docker
- Docker Compose (opcional)

### Local
- Python 3.10+
- pip
- SQLite3

## 🔄 CI/CD

El proyecto incluye GitHub Actions workflow en `.github/workflows/docker-push-ghcr.yml` ("Publicar imagen en GHCR"):
- ✅ Build de imagen Docker multi-arquitectura (`linux/amd64`, `linux/arm64`) con Buildx
- ✅ Publicación en GitHub Container Registry (`ghcr.io`) con tags automáticos (`latest`, `main-<sha>`, semver para tags `v*`)
- ✅ Ejecución en runner self-hosted
- ✅ Despliegue automático a clúster K3s vía workflow reutilizable (`gabrielWYP/K3S_Infra`)

## 📝 Documentación Adicional

- [TECHNICAL.md](TECHNICAL.md) - Especificaciones técnicas detalladas
- [BACKEND_STRUCTURE.md](BACKEND_STRUCTURE.md) - Estructura del backend

## 🛠️ Desarrollo Local

```bash
# Activar entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o en Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r backend/requirements.txt

# Ejecutar en modo desarrollo
cd backend
python app.py

# Abre http://localhost:5000 en tu navegador
# Los cambios se reflejan automáticamente (hot-reload)
```

## 📚 Modelo RIASEC

**RIASEC** es una clasificación desarrollada por John Holland que tipifica ocupaciones en 6 categorías:

- **R (Realista)**: Trabajo manual, técnico, al aire libre
- **I (Investigador)**: Análisis, investigación científica
- **A (Artístico)**: Creatividad, expresión, artes
- **S (Social)**: Interacción con personas, ayuda, enseñanza
- **E (Empresario)**: Liderazgo, emprendimiento, ventas
- **C (Convencional)**: Orden, procedimientos, administración

El sistema calcula un perfil del usuario en estas 6 dimensiones y lo compara con el modelo de ocupaciones para encontrar las carreras con mejor matching.

## 🎯 Algoritmo de Predicción

1. Se calcula el perfil RIASEC del usuario a partir de sus respuestas al test
2. Se carga el modelo de ocupaciones (basado en O*NET) desde Oracle, cacheado en memoria
3. Se calcula la similitud de coseno entre el perfil del usuario y cada ocupación
4. Se seleccionan las 5 ocupaciones más afines y sus carreras asociadas (incluye carreras peruanas)
5. Se retorna la ocupación más afín y las sugerencias ordenadas por relevancia

## 📄 Licencia

Proyecto educativo - Derechos reservados
