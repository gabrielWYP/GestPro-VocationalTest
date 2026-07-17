"""
Servicio de Autenticación de Usuarios
Gestiona registro y login de usuarios con contraseñas hasheadas
"""

import hashlib
import hmac
import logging
from typing import Any, Optional

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from db.db_config import OracleConnection
from config import ORACLE_SCHEMA

logger = logging.getLogger(__name__)
password_hasher = PasswordHasher()


class AuthService:
    """Servicio de autenticación de usuarios"""

    @staticmethod
    def hash_password(password: str) -> str:
        """Hash a password using Argon2id with a unique random salt.

        Args:
            password: Plain-text password.

        Returns:
            Encoded Argon2id hash containing its salt and parameters.
        """
        return password_hasher.hash(password)

    @staticmethod
    def verify_password(password: str, stored_hash: str) -> bool:
        """Verify Argon2id hashes and legacy unsalted SHA-256 hashes.

        Legacy support is intentionally verification-only so a successful login
        can migrate the stored credential to Argon2id.

        Args:
            password: Plain-text password supplied by the user.
            stored_hash: Encoded Argon2id hash or legacy SHA-256 digest.

        Returns:
            True when the password matches the stored credential.
        """
        if stored_hash.startswith("$argon2"):
            try:
                return password_hasher.verify(stored_hash, password)
            except (VerificationError, InvalidHashError):
                return False

        legacy_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
        return hmac.compare_digest(legacy_hash, stored_hash)

    @staticmethod
    def register_user(
        nombre: str,
        apellido: str,
        correo: str,
        password: str,
    ) -> dict[str, Any]:
        """
        Registra un nuevo usuario en la base de datos
        Args:
            nombre: Nombre del usuario
            apellido: Apellido del usuario
            correo: Email del usuario (debe ser único)
            password: Contraseña en texto plano
        Returns:
            dict con el resultado {'success': bool, 'message': str, 'user_id': int/None}
        """
        try:
            with OracleConnection() as conn:
                with conn.cursor() as cursor:
                    # Verificar si el usuario ya existe
                    cursor.execute(
                        f"SELECT CORREO FROM {ORACLE_SCHEMA}.USUARIO WHERE CORREO = :correo",
                        {'correo': correo}
                    )
                    if cursor.fetchone():
                        return {
                            'success': False,
                            'message': 'El correo ya está registrado',
                            'user_id': None
                        }

                    # Hashear contraseña
                    password_hash = AuthService.hash_password(password)

                    # Insertar nuevo usuario
                    cursor.execute(
                        f"""INSERT INTO {ORACLE_SCHEMA}.USUARIO (NOMBRE, APELLIDO, CORREO, PASSWORD) 
                           VALUES (:nombre, :apellido, :correo, :password)""",
                        {
                            'nombre': nombre,
                            'apellido': apellido,
                            'correo': correo,
                            'password': password_hash
                        }
                    )
                    conn.commit()

            logger.info(f"Usuario registrado: {correo}")
            return {
                'success': True,
                'message': 'Usuario registrado exitosamente',
                'user_id': None
            }

        except Exception:
            logger.exception("Error al registrar usuario")
            return {
                'success': False,
                'message': 'Error al registrar el usuario',
                'user_id': None
            }

    @staticmethod
    def login_user(correo: str, password: str) -> dict[str, Any]:
        """
        Valida las credenciales del usuario
        Args:
            correo: Email del usuario
            password: Contraseña en texto plano
        Returns:
            dict con el resultado {'success': bool, 'message': str, 'user': dict/None}
        """
        try:
            with OracleConnection() as conn:
                with conn.cursor() as cursor:
                    # Buscar usuario por correo
                    cursor.execute(
                        f"""SELECT ID, NOMBRE, APELLIDO, CORREO, PASSWORD 
                           FROM {ORACLE_SCHEMA}.USUARIO WHERE CORREO = :correo""",
                        {'correo': correo}
                    )
                    result = cursor.fetchone()

                    if not result:
                        return {
                            'success': False,
                            'message': 'Correo o contraseña incorrectos',
                            'user': None
                        }

                    usuario_id, nombre, apellido, correo_db, password_hash = result

                    # Verificar Argon2id o el formato SHA-256 heredado.
                    if not AuthService.verify_password(password, password_hash or ""):
                        return {
                            'success': False,
                            'message': 'Correo o contraseña incorrectos',
                            'user': None
                        }

                    # Migración transparente tras autenticar correctamente.
                    if not (password_hash or "").startswith("$argon2"):
                        cursor.execute(
                            f"""UPDATE {ORACLE_SCHEMA}.USUARIO
                                SET PASSWORD = :password_hash
                                WHERE ID = :usuario_id""",
                            {
                                "password_hash": AuthService.hash_password(password),
                                "usuario_id": usuario_id,
                            },
                        )
                        conn.commit()

            logger.info(f"Usuario logueado: {correo}")
            return {
                'success': True,
                'message': 'Login exitoso',
                'user': {
                    'id': usuario_id,
                    'nombre': nombre,
                    'apellido': apellido,
                    'correo': correo_db
                }
            }

        except Exception:
            logger.exception("Error al hacer login")
            return {
                'success': False,
                'message': 'Error al iniciar sesión',
                'user': None
            }

    @staticmethod
    def get_user_by_email(correo: str) -> Optional[dict[str, str]]:
        """
        Obtiene información de un usuario por su correo
        Args:
            correo: Email del usuario
        Returns:
            dict con datos del usuario o None si no existe
        """
        try:
            with OracleConnection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        f"""SELECT NOMBRE, APELLIDO, CORREO
                           FROM {ORACLE_SCHEMA}.USUARIO WHERE CORREO = :correo""",
                        {'correo': correo}
                    )
                    result = cursor.fetchone()

                    if not result:
                        return None

                    nombre, apellido, correo_db = result
                    return {
                        'NOMBRE': nombre,
                        'APELLIDO': apellido,
                        'CORREO': correo_db,
                    }

        except Exception:
            logger.exception("Error al obtener usuario")
            return None
