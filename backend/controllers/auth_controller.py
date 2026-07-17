"""
Controlador de Autenticación
Maneja las peticiones HTTP de registro y login
"""

import logging
from flask import request, jsonify, session
from services.auth_service import AuthService
from utils.decorators import login_required

logger = logging.getLogger(__name__)


class AuthController:
    """Controlador de autenticación"""

    @staticmethod
    def register():
        """
        Endpoint POST /auth/register
        Registra un nuevo usuario
        Body:
        {
            "nombre": "Juan",
            "apellido": "Pérez",
            "correo": "juan@example.com",
            "password": "contraseña123"
        }
        """
        try:
            data = request.get_json(silent=True)

            if not isinstance(data, dict):
                return jsonify({
                    'success': False,
                    'message': 'El cuerpo debe ser JSON válido'
                }), 400

            # Validar campos requeridos
            required_fields = ['nombre', 'apellido', 'correo', 'password']
            if not all(field in data for field in required_fields):
                return jsonify({
                    'success': False,
                    'message': 'Faltan campos requeridos: nombre, apellido, correo, password'
                }), 400

            # Validar que no estén vacíos
            if not all(data[field].strip() for field in required_fields):
                return jsonify({
                    'success': False,
                    'message': 'Los campos no pueden estar vacíos'
                }), 400

            # Validar longitud mínima de contraseña
            if len(data['password']) < 6:
                return jsonify({
                    'success': False,
                    'message': 'La contraseña debe tener al menos 6 caracteres'
                }), 400

            # Registrar usuario
            result = AuthService.register_user(
                nombre=data['nombre'].strip(),
                apellido=data['apellido'].strip(),
                correo=data['correo'].strip().lower(),
                password=data['password']
            )

            if result['success']:
                return jsonify(result), 201
            else:
                return jsonify(result), 400

        except Exception:
            logger.exception("Error en registro")
            return jsonify({
                'success': False,
                'message': 'Error interno del servidor'
            }), 500

    @staticmethod
    def login():
        """
        Endpoint POST /auth/login
        Valida credenciales del usuario
        Body:
        {
            "correo": "juan@example.com",
            "password": "contraseña123"
        }
        """
        try:
            data = request.get_json(silent=True)

            if not isinstance(data, dict):
                return jsonify({
                    'success': False,
                    'message': 'El cuerpo debe ser JSON válido'
                }), 400

            # Validar campos requeridos
            if 'correo' not in data or 'password' not in data:
                return jsonify({
                    'success': False,
                    'message': 'Faltan campos requeridos: correo, password'
                }), 400

            if not data['correo'].strip() or not data['password']:
                return jsonify({
                    'success': False,
                    'message': 'Los campos no pueden estar vacíos'
                }), 400

            # Validar login
            result = AuthService.login_user(
                correo=data['correo'].strip().lower(),
                password=data['password']
            )

            if result['success']:
                # Guardar usuario en sesión (incluyendo ID para operaciones de BD)
                session.permanent = True
                session['usuario'] = {
                    'id': result['user']['id'],
                    'nombre': result['user']['nombre'],
                    'apellido': result['user']['apellido'],
                    'correo': result['user']['correo']
                }
                return jsonify(result), 200
            else:
                return jsonify(result), 401

        except Exception:
            logger.exception("Error en login")
            return jsonify({
                'success': False,
                'message': 'Error interno del servidor'
            }), 500

    @staticmethod
    @login_required
    def get_profile():
        """
        Endpoint GET /auth/profile
        Obtiene exclusivamente el perfil del usuario autenticado
        """
        try:
            correo = session['usuario']['correo'].lower()
            user = AuthService.get_user_by_email(correo)

            if user:
                return jsonify({
                    'success': True,
                    'user': user
                }), 200
            else:
                return jsonify({
                    'success': False,
                    'message': 'Usuario no encontrado'
                }), 404

        except Exception:
            logger.exception("Error al obtener perfil")
            return jsonify({
                'success': False,
                'message': 'Error interno del servidor'
            }), 500

    @staticmethod
    def check_session():
        """
        Endpoint GET /auth/check-session
        Verifica si hay una sesión activa
        Retorna los datos del usuario si existe sesión, sino devuelve no autenticado
        """
        try:
            if 'usuario' in session:
                return jsonify({
                    'success': True,
                    'authenticated': True,
                    'user': session['usuario']
                }), 200
            else:
                return jsonify({
                    'success': True,
                    'authenticated': False,
                    'user': None
                }), 200

        except Exception:
            logger.exception("Error al verificar sesión")
            return jsonify({
                'success': False,
                'message': 'Error interno del servidor'
            }), 500

    @staticmethod
    def logout():
        """
        Endpoint POST /auth/logout
        Cierra la sesión del usuario actual
        """
        try:
            if 'usuario' in session:
                correo = session['usuario'].get('correo')
                session.pop('usuario', None)
                logger.info(f"Usuario deslogueado: {correo}")
            
            return jsonify({
                'success': True,
                'message': 'Sesión cerrada exitosamente'
            }), 200

        except Exception:
            logger.exception("Error al cerrar sesión")
            return jsonify({
                'success': False,
                'message': 'Error interno del servidor'
            }), 500
