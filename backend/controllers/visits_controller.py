"""Controller for privacy-preserving anonymous visit analytics."""

import logging
import re
from uuid import UUID, uuid4

from flask import jsonify, request, session

from services.visits_service import VisitsService
from utils.decorators import login_required

logger = logging.getLogger(__name__)

ALLOWED_PAGES = frozenset({
    "/",
    "/advisory",
    "/career-detail",
    "/careers",
    "/login",
    "/predicciones",
    "/register",
    "/riasec",
    "/test",
    "/test/intro",
    "/test/responder",
    "/upload",
})
UNKNOWN_PAGE = "/otro"
VISITOR_SESSION_KEY = "analytics_visitor_id"
MAX_USER_AGENT_LENGTH = 255


class VisitsController:
    """Controlador para registrar y obtener estadísticas de visitas"""

    @staticmethod
    def _get_or_create_visitor_id() -> str:
        """Return the server-signed anonymous visitor identifier."""
        visitor_id = session.get(VISITOR_SESSION_KEY)
        if isinstance(visitor_id, str):
            try:
                parsed_id = UUID(visitor_id)
                if parsed_id.version == 4 and str(parsed_id) == visitor_id.lower():
                    return visitor_id
            except ValueError:
                pass

        visitor_id = str(uuid4())
        session[VISITOR_SESSION_KEY] = visitor_id
        session.permanent = True
        return visitor_id

    @staticmethod
    def _detect_device_type(user_agent: str) -> str:
        """Infer a coarse device category from the server-observed user agent."""
        normalized = user_agent.lower()
        if re.search(r"ipad|tablet|android(?!.*mobile)", normalized):
            return "tablet"
        if re.search(
            r"mobile|android|iphone|ipod|blackberry|iemobile|opera mini",
            normalized,
        ):
            return "mobile"
        return "desktop" if normalized else "desconocido"
    
    @staticmethod
    def register_visit():
        """Register an anonymous visit using server-derived identity metadata.

        Only ``page`` is accepted from the request body and it is restricted to
        known application routes. Identity, address, user agent, and device type
        are derived from the signed session or the HTTP request boundary.
        """
        try:
            data = request.get_json(silent=True)
            if not isinstance(data, dict):
                return jsonify({
                    'success': False,
                    'message': 'El cuerpo debe ser JSON válido'
                }), 400

            requested_page = data.get("page", "/")
            page = requested_page if requested_page in ALLOWED_PAGES else UNKNOWN_PAGE
            visitor_id = VisitsController._get_or_create_visitor_id()
            user_agent = (request.user_agent.string or "")[:MAX_USER_AGENT_LENGTH]
            ip_address = (request.remote_addr or "")[:45]
            device_type = VisitsController._detect_device_type(user_agent)
            
            # Registrar la visita
            result = VisitsService.register_visit(
                visitor_id=visitor_id,
                page=page,
                user_agent=user_agent,
                ip_address=ip_address,
                device_type=device_type
            )
            
            return jsonify(result), 200 if result['success'] else 400
            
        except Exception:
            logger.exception("Error en register_visit")
            return jsonify({
                'success': False,
                'message': 'Error registrando la visita'
            }), 500
    
    @staticmethod
    @login_required
    def get_visitor_info():
        """Return information only for this session's anonymous visitor."""
        try:
            visitor_id = session.get(VISITOR_SESSION_KEY)

            if not visitor_id:
                return jsonify({
                    'success': False,
                    'message': 'No hay información de visita para esta sesión'
                }), 404

            visitor_info = VisitsService.get_visitor_info(visitor_id)

            return jsonify({
                'success': visitor_info is not None,
                'data': visitor_info
            }), 200

        except Exception:
            logger.exception("Error en get_visitor_info")
            return jsonify({
                'success': False,
                'message': 'Error obteniendo la información del visitante'
            }), 500

    @staticmethod
    @login_required
    def get_statistics():
        """Return business analytics to authenticated users only.

        The current user model has no administrator role, so authentication is
        the narrowest authorization boundary supported by the repository.
        """
        try:
            stats = VisitsService.get_visit_statistics()
            
            return jsonify({
                'success': True,
                'statistics': stats
            }), 200
            
        except Exception:
            logger.exception("Error en get_statistics")
            return jsonify({
                'success': False,
                'message': 'Error obteniendo las estadísticas'
            }), 500
