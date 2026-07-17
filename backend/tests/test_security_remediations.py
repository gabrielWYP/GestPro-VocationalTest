"""Regression tests for the documented security findings."""

import hashlib
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import UUID

from flask import Flask, session

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from controllers.auth_controller import AuthController  # noqa: E402
from controllers.upload_controller import UploadController  # noqa: E402
from controllers.visits_controller import (  # noqa: E402
    UNKNOWN_PAGE,
    VisitsController,
)
from services.auth_service import AuthService  # noqa: E402
from services.upload_service import UploadService  # noqa: E402
from services.visits_service import VisitsService  # noqa: E402
from utils.errors import ValidationError  # noqa: E402


def _database_mocks() -> tuple[MagicMock, MagicMock]:
    """Build connection and cursor context-manager mocks."""
    connection = MagicMock()
    cursor = MagicMock()
    connection.__enter__.return_value = connection
    connection.cursor.return_value.__enter__.return_value = cursor
    return connection, cursor


class SecurityControllerTests(unittest.TestCase):
    """Exercise security boundaries through real Flask request handling."""

    def setUp(self) -> None:
        """Create a minimal application exposing only affected endpoints."""
        app = Flask(__name__)
        app.config.update(TESTING=True, SECRET_KEY="unit-test-secret")
        app.add_url_rule(
            "/api/auth/profile",
            "profile",
            AuthController.get_profile,
            methods=["GET"],
        )
        app.add_url_rule(
            "/api/visits/register",
            "register_visit",
            VisitsController.register_visit,
            methods=["POST"],
        )
        app.add_url_rule(
            "/api/visits/info",
            "visitor_info",
            VisitsController.get_visitor_info,
            methods=["GET"],
        )
        app.add_url_rule(
            "/api/visits/statistics",
            "visit_statistics",
            VisitsController.get_statistics,
            methods=["GET"],
        )
        app.add_url_rule(
            "/api/upload/image",
            "upload_image",
            UploadController.upload_image,
            methods=["POST"],
        )
        self.client = app.test_client()

    @patch("controllers.auth_controller.AuthService.get_user_by_email")
    def test_profile_rejects_anonymous_enumeration(
        self,
        get_user: MagicMock,
    ) -> None:
        """An anonymous profile lookup must stop before database access."""
        response = self.client.get(
            "/api/auth/profile?correo=victima@lab.local"
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["message"], "No autenticado")
        get_user.assert_not_called()

    @patch("controllers.auth_controller.AuthService.get_user_by_email")
    def test_profile_uses_session_identity_and_omits_hash(
        self,
        get_user: MagicMock,
    ) -> None:
        """An authenticated lookup must ignore an attacker-selected email."""
        get_user.return_value = {
            "NOMBRE": "Usuario",
            "APELLIDO": "Seguro",
            "CORREO": "propio@lab.local",
        }
        with self.client.session_transaction() as flask_session:
            flask_session["usuario"] = {"correo": "propio@lab.local"}

        response = self.client.get(
            "/api/auth/profile?correo=victima@lab.local"
        )

        self.assertEqual(response.status_code, 200)
        get_user.assert_called_once_with("propio@lab.local")
        self.assertNotIn("PASSWORD", response.get_json()["user"])

    @patch("controllers.visits_controller.VisitsService.register_visit")
    def test_visit_registration_ignores_spoofed_metadata(
        self,
        register_visit: MagicMock,
    ) -> None:
        """Only an allowlisted page may cross the analytics boundary."""
        register_visit.return_value = {"success": True, "visitor_data": {}}
        payload = {
            "visitor_id": "attacker-selected",
            "page": "/HACKEADO-POR-PENTEST",
            "user_agent": "<img src=x onerror=alert(1)>",
            "ip_address": "6.6.6.6",
            "device_type": None,
        }

        first_response = self.client.post(
            "/api/visits/register",
            json=payload,
            headers={
                "CF-Connecting-IP": "6.6.6.6",
                "User-Agent": "Mozilla/5.0 (iPhone; Mobile)",
            },
            environ_overrides={"REMOTE_ADDR": "203.0.113.10"},
        )
        first_call = register_visit.call_args.kwargs
        first_visitor_id = first_call["visitor_id"]

        payload["visitor_id"] = "another-attacker-id"
        self.client.post(
            "/api/visits/register",
            json=payload,
            headers={"User-Agent": "Mozilla/5.0 (iPhone; Mobile)"},
            environ_overrides={"REMOTE_ADDR": "203.0.113.10"},
        )
        second_call = register_visit.call_args.kwargs

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(UUID(first_visitor_id).version, 4)
        self.assertEqual(first_call["page"], UNKNOWN_PAGE)
        self.assertEqual(first_call["ip_address"], "203.0.113.10")
        self.assertEqual(first_call["device_type"], "mobile")
        self.assertEqual(second_call["visitor_id"], first_visitor_id)

    @patch("controllers.visits_controller.VisitsService.get_visit_statistics")
    def test_statistics_require_authentication(
        self,
        get_statistics: MagicMock,
    ) -> None:
        """Business analytics must not be anonymously readable."""
        response = self.client.get("/api/visits/statistics")

        self.assertEqual(response.status_code, 401)
        get_statistics.assert_not_called()

    @patch("controllers.visits_controller.VisitsService.get_visitor_info")
    def test_visitor_info_requires_authentication(
        self,
        get_visitor_info: MagicMock,
    ) -> None:
        """Anonymous callers must not enumerate visitor analytics."""
        response = self.client.get(
            "/api/visits/info?visitor_id=attacker-selected"
        )

        self.assertEqual(response.status_code, 401)
        get_visitor_info.assert_not_called()

    @patch("controllers.upload_controller.UploadService.upload_to_oci")
    def test_upload_requires_authentication(self, upload: MagicMock) -> None:
        """Anonymous uploads must stop before object storage access."""
        response = self.client.post("/api/upload/image")

        self.assertEqual(response.status_code, 401)
        upload.assert_not_called()


class AuthServiceSecurityTests(unittest.TestCase):
    """Verify hashing, migration, and profile projection behavior."""

    def test_argon2_hashes_are_salted_and_verifiable(self) -> None:
        """Two hashes of one password must differ and still verify."""
        first_hash = AuthService.hash_password("password1")
        second_hash = AuthService.hash_password("password1")

        self.assertTrue(first_hash.startswith("$argon2id$"))
        self.assertNotEqual(first_hash, second_hash)
        self.assertTrue(AuthService.verify_password("password1", first_hash))
        self.assertFalse(AuthService.verify_password("incorrecta", first_hash))

    @patch("services.auth_service.OracleConnection")
    def test_legacy_sha256_login_migrates_hash(
        self,
        oracle_connection: MagicMock,
    ) -> None:
        """A valid legacy login must persist a new Argon2id credential."""
        connection, cursor = _database_mocks()
        oracle_connection.return_value = connection
        legacy_hash = hashlib.sha256(b"password1").hexdigest()
        cursor.fetchone.return_value = (
            7,
            "Victima",
            "Lab",
            "victima@lab.local",
            legacy_hash,
        )

        result = AuthService.login_user("victima@lab.local", "password1")

        self.assertTrue(result["success"])
        update_sql = cursor.execute.call_args_list[-1].args[0]
        update_params = cursor.execute.call_args_list[-1].args[1]
        self.assertIn("UPDATE", update_sql)
        self.assertTrue(update_params["password_hash"].startswith("$argon2id$"))
        connection.commit.assert_called_once()

    @patch("services.auth_service.OracleConnection")
    def test_profile_projection_never_selects_password(
        self,
        oracle_connection: MagicMock,
    ) -> None:
        """Profile queries must not retrieve the credential column."""
        _, cursor = _database_mocks()
        oracle_connection.return_value.__enter__.return_value = (
            oracle_connection.return_value
        )
        oracle_connection.return_value.cursor.return_value.__enter__.return_value = cursor
        cursor.fetchone.return_value = ("Usuario", "Seguro", "propio@lab.local")

        result = AuthService.get_user_by_email("propio@lab.local")

        query = cursor.execute.call_args.args[0]
        selected_columns = query.upper().split("FROM", maxsplit=1)[0]
        self.assertNotIn("PASSWORD", selected_columns)
        self.assertNotIn("PASSWORD", result)


class AnalyticsAndUploadServiceTests(unittest.TestCase):
    """Exercise malformed persisted data and image-content bypasses."""

    @patch("services.visits_service.OracleConnection")
    def test_null_analytics_dimensions_are_normalized(
        self,
        oracle_connection: MagicMock,
    ) -> None:
        """Persisted null values must not crash JSON serialization."""
        connection, cursor = _database_mocks()
        oracle_connection.return_value = connection
        cursor.fetchone.side_effect = [(2,), (4,)]
        cursor.fetchall.side_effect = [
            [(None, 1), ("desktop", 1)],
            [(None, 1, 1), ("/", 1, 3)],
        ]

        result = VisitsService.get_visit_statistics()

        self.assertEqual(result["visits_per_device"]["desconocido"], 1)
        self.assertEqual(result["top_visited_pages"][0]["page"], UNKNOWN_PAGE)

    def test_image_validation_uses_signature_not_extension(self) -> None:
        """Executable or mislabeled content must not pass image validation."""
        png = b"\x89PNG\r\n\x1a\n" + b"content"

        self.assertEqual(
            UploadService.validate_image("safe.png", len(png), png),
            "image/png",
        )
        with self.assertRaises(ValidationError):
            UploadService.validate_image(
                "attack.png",
                len(b"<script>alert(1)</script>"),
                b"<script>alert(1)</script>",
            )
        with self.assertRaises(ValidationError):
            UploadService.validate_image(
                "attack.svg",
                len(b"<svg onload=alert(1)></svg>"),
                b"<svg onload=alert(1)></svg>",
            )

    @patch("services.upload_service.requests.put")
    def test_upload_response_never_exposes_write_par(
        self,
        put: MagicMock,
    ) -> None:
        """A successful upload must return only the same-origin proxy URL."""
        put.return_value.status_code = 201
        secret_par = "https://objectstorage.example/p/write-secret/o/"

        with patch("services.upload_service.OCI_PREAUTH_URL", secret_par):
            result = UploadService.upload_to_oci(
                b"\x89PNG\r\n\x1a\ncontent",
                "safe.png",
                "image/png",
            )

        self.assertTrue(result["url"].startswith("/api/image/proxy?path="))
        self.assertNotIn("write-secret", result["url"])


if __name__ == "__main__":
    unittest.main()
