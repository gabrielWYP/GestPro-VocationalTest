"""
Rutas de API (JSON endpoints)
"""
from flask import Blueprint, Response, send_file, request, jsonify
from io import BytesIO
from collections import OrderedDict
import logging
from pathlib import PurePosixPath
import time
from typing import Optional

import requests
from urllib.parse import quote
from config import OCI_PREAUTH_URL_READ
from controllers.test_controller import TestController
from controllers.advisory_controller import AdvisoryController
from controllers.career_controller import CareerController
from controllers.auth_controller import AuthController
from controllers.predictions_controller import PredictionsController
from controllers.visits_controller import VisitsController
from controllers.upload_controller import UploadController
from controllers.nps_controller import NpsController
from services.upload_service import UploadService

api_bp = Blueprint('api', __name__, url_prefix='/api')
logger = logging.getLogger(__name__)

IMAGE_PROXY_CACHE_TTL_SECONDS = 3600
IMAGE_PROXY_CACHE_MAX_ITEMS = 256
image_proxy_cache = OrderedDict()
PROXY_CONTENT_TYPES = {
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.gif': 'image/gif',
    '.webp': 'image/webp',
    '.svg': 'image/svg+xml',
}


def _normalize_image_path(image_path: str) -> Optional[str]:
    """Validate an OCI object path before appending it to the configured PAR."""
    if not image_path or len(image_path) > 255:
        return None
    if '\\' in image_path or any(ord(character) < 32 for character in image_path):
        return None

    path = PurePosixPath(image_path)
    if path.is_absolute() or '..' in path.parts:
        return None
    if path.suffix.lower() not in PROXY_CONTENT_TYPES:
        return None
    return str(path)


def _build_image_response(image_bytes: bytes, content_type: str) -> Response:
    """Build a hardened response for proxied image content."""
    is_svg = content_type == 'image/svg+xml'
    response_obj = send_file(
        BytesIO(image_bytes),
        mimetype=content_type,
        as_attachment=is_svg,
        download_name='image.svg' if is_svg else None,
    )
    response_obj.headers['Cache-Control'] = (
        f'public, max-age={IMAGE_PROXY_CACHE_TTL_SECONDS}'
    )
    response_obj.headers['X-Content-Type-Options'] = 'nosniff'
    response_obj.headers['Content-Security-Policy'] = "default-src 'none'; sandbox"
    return response_obj


# Auth endpoints
api_bp.add_url_rule('/auth/register', 'register', 
                    AuthController.register, methods=['POST'])
api_bp.add_url_rule('/auth/login', 'login',
                    AuthController.login, methods=['POST'])
api_bp.add_url_rule('/auth/profile', 'get_profile',
                    AuthController.get_profile, methods=['GET'])
api_bp.add_url_rule('/auth/check-session', 'check_session',
                    AuthController.check_session, methods=['GET'])
api_bp.add_url_rule('/auth/logout', 'logout',
                    AuthController.logout, methods=['POST'])

# Test endpoints
api_bp.add_url_rule('/test-submit', 'submit_test', 
                    TestController.submit_test, methods=['POST'])

api_bp.add_url_rule('/test-questions', 'get_test_questions',
                    TestController.get_afirmaciones_controller, methods=['GET'])

api_bp.add_url_rule('/test-status', 'get_test_status',
                    TestController.get_test_status, methods=['GET'])

api_bp.add_url_rule('/reset-test', 'reset_test',
                    TestController.reset_test, methods=['POST'])

api_bp.add_url_rule('/save-answers', 'save_answers',
                    TestController.save_answers, methods=['POST'])

# Predictions endpoints
api_bp.add_url_rule('/predict-careers', 'predict_careers',
                    PredictionsController.predict_careers, methods=['POST'])
api_bp.add_url_rule('/occupations', 'get_occupations',
                    PredictionsController.get_occupations, methods=['GET'])

# Advisory endpoints
api_bp.add_url_rule('/advisors', 'get_advisors',
                    AdvisoryController.get_advisors, methods=['GET'])
api_bp.add_url_rule('/advisory-submit', 'book_advisory',
                    AdvisoryController.book_advisory, methods=['POST'])
api_bp.add_url_rule('/available-times', 'get_available_times',
                    AdvisoryController.get_available_times, methods=['GET'])
api_bp.add_url_rule('/booked-slots', 'get_booked_slots',
                    AdvisoryController.get_booked_slots, methods=['GET'])
api_bp.add_url_rule('/advisory/my-bookings', 'get_my_bookings',
                    AdvisoryController.get_my_bookings, methods=['GET'])
api_bp.add_url_rule('/advisory/<int:booking_id>', 'cancel_booking',
                    AdvisoryController.cancel_booking, methods=['DELETE'])

# Career endpoints
api_bp.add_url_rule('/careers/list', 'get_careers_list',
                    CareerController.get_careers_list, methods=['GET'])
api_bp.add_url_rule('/careers/all', 'get_all_careers_full',
                    CareerController.get_all_careers_full, methods=['GET'])
api_bp.add_url_rule('/careers/<int:career_id>/detail', 'get_career_detail',
                    CareerController.get_career_detail, methods=['GET'])
api_bp.add_url_rule('/careers', 'get_all_careers',
                    CareerController.get_all_careers, methods=['GET'])
api_bp.add_url_rule('/careers/<int:career_id>', 'get_career',
                    CareerController.get_career, methods=['GET'])
api_bp.add_url_rule('/careers/clear-cache', 'clear_careers_cache',
                    CareerController.clear_cache, methods=['POST'])

# Visits endpoints (para rastrear visitantes anónimos)
api_bp.add_url_rule('/visits/register', 'register_visit',
                    VisitsController.register_visit, methods=['POST'])
api_bp.add_url_rule('/visits/info', 'get_visitor_info',
                    VisitsController.get_visitor_info, methods=['GET'])
api_bp.add_url_rule('/visits/statistics', 'get_visit_statistics',
                    VisitsController.get_statistics, methods=['GET'])

# Upload endpoints (subida de imágenes a OCI)
api_bp.add_url_rule('/upload/image', 'upload_image',
                    UploadController.upload_image, methods=['POST'])
api_bp.add_url_rule('/upload/images', 'upload_multiple_images',
                    UploadController.upload_multiple_images, methods=['POST'])

# NPS endpoints
api_bp.add_url_rule('/nps/check', 'nps_check',
                    NpsController.check_eligibility, methods=['GET'])
api_bp.add_url_rule('/nps/update-time', 'nps_update_time',
                    NpsController.update_time, methods=['POST'])
api_bp.add_url_rule('/nps/submit', 'nps_submit',
                    NpsController.submit_response, methods=['POST'])
api_bp.add_url_rule('/nps/status', 'nps_status',
                    NpsController.get_status, methods=['GET'])


# Image proxy endpoint (sirve imágenes desde OCI sin problemas CORS)
@api_bp.route('/image/proxy', methods=['GET'])
def proxy_image():
    """
    Proxy para servir imágenes desde OCI Object Storage
    Soluciona problemas de CORS descargando en backend y reenviando
    
    Parámetro: path = ruta relativa (ej: 'ikigais_images/Administración de Empresas.svg')
    Uso: GET /api/image/proxy?path=ikigais_images/logo.svg
    """
    try:
        # Obtener ruta desde parámetro
        image_path = _normalize_image_path(request.args.get('path', ''))
        
        if not image_path:
            return jsonify({'error': 'Ruta de imagen inválida'}), 400
        
        # Intentar primero con la ruta recibida y luego con fallback al nombre de archivo
        candidate_paths = [image_path]
        if '/' in image_path:
            candidate_paths.append(image_path.rsplit('/', 1)[-1])

        now = time.time()

        # 1) Buscar primero en cache de proxy
        for candidate in candidate_paths:
            cached_item = image_proxy_cache.get(candidate)
            if not cached_item:
                continue

            if cached_item['expires_at'] <= now:
                image_proxy_cache.pop(candidate, None)
                continue

            image_proxy_cache.move_to_end(candidate)
            return _build_image_response(
                cached_item['content'],
                cached_item['content_type'],
            )

        # 2) Si no existe en cache, descargar desde OCI
        image_bytes = None
        content_type = None
        final_path = None

        for candidate in candidate_paths:
            candidate_urls = []
            if OCI_PREAUTH_URL_READ:
                encoded_path = quote(candidate, safe='/')
                candidate_urls.append(OCI_PREAUTH_URL_READ + encoded_path)

            for oci_url in candidate_urls:
                try:
                    current_response = requests.get(oci_url, timeout=10)
                except requests.exceptions.RequestException:
                    continue

                if current_response.status_code == 200:
                    candidate_bytes = current_response.content
                    if len(candidate_bytes) > UploadService.MAX_FILE_SIZE:
                        continue

                    suffix = PurePosixPath(candidate).suffix.lower()
                    expected_type = PROXY_CONTENT_TYPES[suffix]
                    detected_type = UploadService.detect_image_mime(candidate_bytes)
                    if expected_type != 'image/svg+xml' and detected_type != expected_type:
                        continue

                    image_bytes = candidate_bytes
                    content_type = expected_type
                    final_path = candidate
                    break

            if image_bytes is not None:
                break

        if image_bytes is None:
            return jsonify({'error': 'Error descargando imagen: 404'}), 404

        # Guardar en cache en memoria
        image_proxy_cache[final_path] = {
            'content': image_bytes,
            'content_type': content_type,
            'expires_at': now + IMAGE_PROXY_CACHE_TTL_SECONDS
        }
        image_proxy_cache.move_to_end(final_path)

        while len(image_proxy_cache) > IMAGE_PROXY_CACHE_MAX_ITEMS:
            image_proxy_cache.popitem(last=False)
        
        return _build_image_response(image_bytes, content_type)
    
    except Exception:
        logger.exception("Error en proxy de imagen")
        return jsonify({'error': 'Error interno al obtener la imagen'}), 500

#ci/cd
