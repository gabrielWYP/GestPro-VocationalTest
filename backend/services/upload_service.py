"""
Servicio para subir archivos a Oracle Cloud Infrastructure (OCI)
Usa URL pre-autenticada para subir imágenes al bucket
"""
import logging
import os
import uuid
import mimetypes
from datetime import datetime
from typing import Optional
from urllib.parse import quote

import requests
from config import OCI_PREAUTH_URL
from utils.errors import ValidationError

logger = logging.getLogger(__name__)


class UploadService:
    """Servicio para manejar subida de archivos a OCI"""
    
    ALLOWED_IMAGE_TYPES = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.webp': 'image/webp',
    }
    ALLOWED_EXTENSIONS = frozenset(ALLOWED_IMAGE_TYPES)
    
    # Tamaño máximo de archivo: 10MB
    MAX_FILE_SIZE = 10 * 1024 * 1024
    
    @staticmethod
    def detect_image_mime(file_content: bytes) -> Optional[str]:
        """Detect the MIME type of a supported raster image by signature.

        Args:
            file_content: Raw file content.

        Returns:
            The canonical MIME type, or None when the signature is unsupported.
        """
        if file_content.startswith(b'\xff\xd8\xff'):
            return 'image/jpeg'
        if file_content.startswith(b'\x89PNG\r\n\x1a\n'):
            return 'image/png'
        if file_content.startswith((b'GIF87a', b'GIF89a')):
            return 'image/gif'
        if (
            file_content.startswith(b'RIFF')
            and len(file_content) >= 12
            and file_content[8:12] == b'WEBP'
        ):
            return 'image/webp'
        return None

    @staticmethod
    def validate_image(filename: str, file_size: int, file_content: bytes) -> str:
        """Validate extension, size, and binary signature of an image.
        
        Args:
            filename: Original filename.
            file_size: File size in bytes.
            file_content: Raw content used for signature validation.
            
        Returns:
            Canonical MIME type detected from the file content.

        Raises:
            ValidationError: If the file is empty, oversized, or spoofed.
        """
        if not filename:
            raise ValidationError("Nombre de archivo vacío")
        
        # Validar extensión
        ext = os.path.splitext(filename.lower())[1]
        if ext not in UploadService.ALLOWED_EXTENSIONS:
            raise ValidationError(
                f"Extensión no permitida. Solo se permiten: {', '.join(UploadService.ALLOWED_EXTENSIONS)}"
            )
        
        # Validar tamaño
        if file_size > UploadService.MAX_FILE_SIZE:
            max_mb = UploadService.MAX_FILE_SIZE / (1024 * 1024)
            raise ValidationError(f"Archivo muy grande. Tamaño máximo: {max_mb}MB")

        if file_size == 0 or len(file_content) != file_size:
            raise ValidationError("El archivo está vacío o incompleto")

        detected_mime = UploadService.detect_image_mime(file_content)
        expected_mime = UploadService.ALLOWED_IMAGE_TYPES[ext]
        if detected_mime != expected_mime:
            raise ValidationError(
                "El contenido del archivo no corresponde a una imagen permitida"
            )
        
        return detected_mime
    
    @staticmethod
    def generate_unique_filename(original_filename: str) -> str:
        """
        Genera un nombre único para el archivo
        
        Args:
            original_filename (str): Nombre original del archivo
            
        Returns:
            str: Nombre único con timestamp y UUID
        """
        ext = os.path.splitext(original_filename.lower())[1]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_id = str(uuid.uuid4())[:8]
        return f"{timestamp}_{unique_id}{ext}"
    
    @staticmethod
    def upload_to_oci(
        file_content: bytes,
        filename: str,
        content_type: Optional[str] = None,
    ) -> dict[str, object]:
        """
        Sube un archivo a OCI usando URL pre-autenticada
        
        Args:
            file_content (bytes): Contenido del archivo
            filename (str): Nombre del archivo
            content_type (str, optional): Tipo MIME del archivo
            
        Returns:
            dict: Información sobre el archivo subido
            
        Raises:
            ValidationError: Si hay error en la validación
            Exception: Si hay error en la subida
        """
        try:
            # Validar que existe la URL de OCI
            if not OCI_PREAUTH_URL:
                raise ValidationError("URL de OCI no configurada en variables de entorno")
            
            # Generar nombre único
            unique_filename = UploadService.generate_unique_filename(filename)
            
            # Determinar content type si no se proporciona
            if not content_type:
                content_type, _ = mimetypes.guess_type(filename)
                if not content_type:
                    content_type = 'application/octet-stream'
            
            # Construir URL completa
            upload_url = f"{OCI_PREAUTH_URL}{unique_filename}"
            
            # Headers para la petición
            headers = {
                'Content-Type': content_type
            }
            
            logger.info(f"Subiendo archivo: {unique_filename} ({len(file_content)} bytes)")
            
            # Hacer PUT request para subir el archivo
            response = requests.put(
                upload_url,
                data=file_content,
                headers=headers,
                timeout=30
            )
            
            # Verificar respuesta
            if response.status_code in [200, 201]:
                logger.info(f"✓ Archivo subido exitosamente: {unique_filename}")
                
                return {
                    'success': True,
                    'filename': unique_filename,
                    'original_filename': filename,
                    # Never expose the write PAR. Reads stay behind the proxy.
                    'url': f"/api/image/proxy?path={quote(unique_filename)}",
                    'size': len(file_content),
                    'content_type': content_type,
                    'uploaded_at': datetime.now().isoformat()
                }
            else:
                logger.error("Error subiendo archivo. Status: %s", response.status_code)
                raise RuntimeError("OCI rechazó la carga")
                
        except requests.exceptions.RequestException:
            logger.exception("Error de conexión al subir archivo")
            raise RuntimeError("No se pudo conectar con el almacenamiento")
        except Exception:
            logger.exception("Error inesperado al subir archivo")
            raise
    
    @staticmethod
    def delete_from_oci(filename):
        """
        Elimina un archivo de OCI (requeriría autenticación adicional)
        
        Nota: Las URLs pre-autenticadas normalmente solo permiten PUT/GET,
        no DELETE. Esta función requeriría configuración adicional con
        credenciales de OCI.
        
        Args:
            filename (str): Nombre del archivo a eliminar
            
        Returns:
            dict: Resultado de la operación
        """
        logger.warning("La eliminación de archivos requiere autenticación adicional de OCI")
        raise NotImplementedError(
            "La eliminación requiere configurar credenciales de OCI completas"
        )
