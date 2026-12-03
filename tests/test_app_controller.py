import base64
import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import flet as ft
from supabase_auth.errors import AuthApiError

from controllers.app_controller import AppController
from main import _is_service_role_key


class FakePage:
    def __init__(self) -> None:
        self.controls = []
        self.query = SimpleNamespace(to_dict={})

    def clean(self) -> None:
        self.controls.clear()

    def add(self, control) -> None:
        self.controls.append(control)

    def update(self) -> None:
        pass


def collect_text(control) -> list[str]:
    values = [control.value] if isinstance(control, ft.Text) else []
    for child in getattr(control, "controls", []) or []:
        values.extend(collect_text(child))
    content = getattr(control, "content", None)
    if content is not None:
        values.extend(collect_text(content))
    return values


def find_text_field(control, label: str) -> ft.TextField | None:
    if (
        isinstance(control, ft.TextField)
        and isinstance(control.label, str)
        and control.label.startswith(label)
    ):
        return control
    for child in getattr(control, "controls", []) or []:
        found = find_text_field(child, label)
        if found is not None:
            return found
    content = getattr(control, "content", None)
    if content is not None:
        return find_text_field(content, label)
    return None


class AppControllerTests(unittest.TestCase):
    def test_expired_confirmation_link_shows_recovery_instructions(self) -> None:
        page = FakePage()
        page.query = SimpleNamespace(
            to_dict={"error": "access_denied", "error_code": "otp_expired"}
        )
        controller = AppController(page, SimpleNamespace(auth=SimpleNamespace()))

        controller.start()

        self.assertIn(
            "Peça um novo e-mail de confirmação",
            "\n".join(collect_text(page.controls[0])),
        )

    def test_service_role_keys_are_rejected_in_both_formats(self) -> None:
        claims = base64.urlsafe_b64encode(
            json.dumps({"role": "service_role"}).encode()
        ).decode().rstrip("=")

        self.assertTrue(_is_service_role_key("sb_secret_example"))
        self.assertTrue(_is_service_role_key(f"header.{claims}.signature"))
        self.assertFalse(_is_service_role_key("sb_publishable_example"))

    def test_login_errors_are_generic(self) -> None:
        auth = SimpleNamespace(
            sign_in_with_password=Mock(
                side_effect=RuntimeError("internal auth detail")
            )
        )
        page = FakePage()
        controller = AppController(page, SimpleNamespace(auth=auth))

        with self.assertLogs(level="ERROR"):
            controller.login("student@example.com", "wrong-password")

        visible_text = "\n".join(collect_text(page.controls[0]))
        self.assertIn("E-mail ou senha inválidos.", visible_text)
        self.assertNotIn("internal auth detail", visible_text)

    def test_protected_task_operation_requires_a_user(self) -> None:
        page = FakePage()
        controller = AppController(page, SimpleNamespace(auth=SimpleNamespace()))
        controller.model = Mock()

        controller.save_task(None, "", "", "", "", "")

        controller.model.save_task.assert_not_called()
        self.assertIn(
            "Entre na sua conta para continuar.",
            "\n".join(collect_text(page.controls[0])),
        )

    def test_registration_redirects_confirmation_to_configured_app_url(self) -> None:
        auth = SimpleNamespace(
            sign_up=Mock(return_value=SimpleNamespace(session=None, user=object()))
        )
        controller = AppController(FakePage(), SimpleNamespace(auth=auth))

        with patch.dict(os.environ, {"APP_URL": "http://localhost:8080/"}):
            controller.register("aluna@instituicao.edu.br", "valid-pass-123")

        auth.sign_up.assert_called_once_with(
            {
                "email": "aluna@instituicao.edu.br",
                "password": "valid-pass-123",
                "options": {"email_redirect_to": "http://localhost:8080"},
            }
        )
        self.assertEqual(controller.pending_email, "aluna@instituicao.edu.br")
        self.assertEqual(
            find_text_field(controller.page.controls[0], "E-mail").value,
            "aluna@instituicao.edu.br",
        )

    def test_resending_confirmation_uses_configured_app_url(self) -> None:
        auth = SimpleNamespace(resend=Mock())
        controller = AppController(FakePage(), SimpleNamespace(auth=auth))
        controller.pending_email = "student@example.com"

        with patch.dict(os.environ, {"APP_URL": "http://localhost:8080/"}):
            controller.resend_confirmation("")

        auth.resend.assert_called_once_with(
            {
                "type": "signup",
                "email": "student@example.com",
                "options": {"email_redirect_to": "http://localhost:8080"},
            }
        )

    def test_registration_rate_limit_has_a_clear_retry_message(self) -> None:
        auth = SimpleNamespace(
            sign_up=Mock(
                side_effect=AuthApiError(
                    "email rate limit exceeded",
                    429,
                    "over_email_send_rate_limit",
                )
            )
        )
        page = FakePage()
        controller = AppController(page, SimpleNamespace(auth=auth))

        with self.assertLogs(level="ERROR"):
            controller.register("aluna@instituicao.edu.br", "valid-pass-123")

        self.assertIn(
            "Aguarde antes de tentar novamente.",
            "\n".join(collect_text(page.controls[0])),
        )


if __name__ == "__main__":
    unittest.main()
