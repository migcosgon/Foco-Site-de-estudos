import logging
import os
from typing import Any

import flet as ft
from supabase import Client
from supabase_auth.errors import AuthApiError

from models.study_model import StudyModel
from views.dashboard_view import render_dashboard
from views.login_view import render_login


class AppController:
    def __init__(self, page: ft.Page, client: Client) -> None:
        self.page = page
        self.client = client
        self.model = StudyModel(client)
        self.user: Any | None = None
        self.pending_email = ""
        self.profile: dict[str, Any] = {}
        self.subjects: list[dict[str, Any]] = []
        self.tasks: list[dict[str, Any]] = []

    def start(self) -> None:
        query = getattr(self.page, "query", None)
        parameters = getattr(query, "to_dict", {})
        error_code = parameters.get("error_code") if isinstance(parameters, dict) else None
        if error_code == "otp_expired":
            self.show_login(
                "Este link de confirmação expirou ou já foi usado. "
                "Peça um novo e-mail de confirmação e abra o link mais recente."
            )
            return
        self.show_login()

    def show_login(self, notice: str | None = None) -> None:
        self.page.clean()
        self.page.add(
            render_login(
                self.page,
                self.login,
                self.register,
                self.resend_confirmation,
                notice,
                email_value=self.pending_email,
            )
        )
        self.page.update()

    def _show_dashboard(self, error_message: str | None = None) -> None:
        self.page.clean()
        self.page.add(
            render_dashboard(
                self.page,
                self,
                self.profile,
                self.subjects,
                self.tasks,
                error_message,
            )
        )
        self.page.update()

    def _notify(self, message: str) -> None:
        self.page.open(ft.SnackBar(content=ft.Text(message)))

    def _require_user(self) -> str | None:
        if self.user is None:
            self.show_login("Entre na sua conta para continuar.")
            return None
        return str(self.user.id)

    def _load_dashboard(self) -> bool:
        user_id = self._require_user()
        if user_id is None:
            return False
        try:
            email = getattr(self.user, "email", "") or ""
            self.profile = self.model.get_or_create_profile(user_id, email)
            self.subjects = self.model.list_subjects(user_id)
            self.tasks = self.model.list_tasks(user_id)
        except Exception:
            logging.exception("Falha ao carregar os dados do usuário.")
            self.profile = {}
            self.subjects = []
            self.tasks = []
            self._show_dashboard(
                "Não foi possível carregar seus dados. Tente novamente mais tarde."
            )
            return False
        self._show_dashboard()
        return True

    def login(self, email: str, password: str) -> None:
        self.pending_email = email.strip()
        if (
            not self.pending_email
            or len(self.pending_email) > 254
            or not password
            or len(password) > 128
        ):
            self.show_login("E-mail ou senha inválidos.")
            return
        try:
            response = self.client.auth.sign_in_with_password(
                {"email": self.pending_email, "password": password}
            )
            if response.user is None:
                raise RuntimeError("A autenticação não retornou um usuário.")
            self.user = response.user
            self._load_dashboard()
        except Exception:
            logging.exception("Falha de autenticação.")
            self.show_login("E-mail ou senha inválidos.")

    def register(self, email: str, password: str) -> None:
        cleaned_email = email.strip()
        self.pending_email = cleaned_email
        if "@" not in cleaned_email or len(cleaned_email) > 254:
            self.show_login("Informe um e-mail válido.")
            return
        if len(password) < 8 or len(password) > 128:
            self.show_login("A senha deve ter entre 8 e 128 caracteres.")
            return
        try:
            response = self.client.auth.sign_up(
                {
                    "email": cleaned_email,
                    "password": password,
                    "options": {
                        "email_redirect_to": os.environ.get(
                            "APP_URL", "http://localhost:8080"
                        ).rstrip("/")
                    },
                }
            )
            if response.session is not None and response.user is not None:
                self.user = response.user
                self._load_dashboard()
            else:
                self.show_login(
                    "Conta criada. Confirme seu e-mail e depois entre no sistema."
                )
        except AuthApiError as error:
            logging.exception("Falha ao criar uma conta.")
            if error.status == 429 or error.code in {
                "over_email_send_rate_limit",
                "over_request_rate_limit",
            }:
                self.show_login(
                    "O limite temporário de envio de e-mails foi atingido. "
                    "Aguarde antes de tentar novamente."
                )
            else:
                self.show_login(
                    "Não foi possível criar a conta. Confira os dados e tente novamente."
                )
        except Exception:
            logging.exception("Falha ao criar uma conta.")
            self.show_login("Não foi possível criar a conta. Confira os dados e tente novamente.")

    def resend_confirmation(self, email: str) -> None:
        cleaned_email = email.strip() or self.pending_email
        if "@" not in cleaned_email or len(cleaned_email) > 254:
            self.show_login("Informe um e-mail válido para reenviar a confirmação.")
            return
        self.pending_email = cleaned_email
        try:
            self.client.auth.resend(
                {
                    "type": "signup",
                    "email": cleaned_email,
                    "options": {
                        "email_redirect_to": os.environ.get(
                            "APP_URL", "http://localhost:8080"
                        ).rstrip("/")
                    },
                }
            )
        except AuthApiError as error:
            logging.exception("Falha ao reenviar o e-mail de confirmação.")
            if error.status == 429 or error.code in {
                "over_email_send_rate_limit",
                "over_request_rate_limit",
            }:
                self.show_login(
                    "O limite temporário de envio de e-mails foi atingido. "
                    "Aguarde antes de tentar novamente."
                )
            else:
                self.show_login(
                    "Não foi possível reenviar a confirmação. Tente novamente."
                )
            return
        except Exception:
            logging.exception("Falha ao reenviar o e-mail de confirmação.")
            self.show_login("Não foi possível reenviar a confirmação. Tente novamente.")
            return
        self.show_login(
            "Se a conta precisar de confirmação, um novo e-mail foi solicitado."
        )

    def logout(self) -> None:
        if self._require_user() is None:
            return
        try:
            self.client.auth.sign_out()
        except Exception:
            logging.exception("Falha ao encerrar a sessão.")
            self.user = None
            self.pending_email = ""
            self.profile = {}
            self.subjects = []
            self.tasks = []
            self.show_login("Não foi possível confirmar a saída. Entre novamente.")
            return
        self.user = None
        self.pending_email = ""
        self.profile = {}
        self.subjects = []
        self.tasks = []
        self.show_login("Você saiu da sua conta.")

    def save_profile(self, name: str) -> None:
        user_id = self._require_user()
        if user_id is None:
            return
        try:
            self.model.update_profile(user_id, name)
        except ValueError as error:
            self._notify(str(error))
            return
        except Exception:
            logging.exception("Falha ao atualizar o perfil.")
            self._notify("Não foi possível salvar o perfil. Tente novamente.")
            return
        if self._load_dashboard():
            self._notify("Perfil atualizado.")

    def save_subject(
        self, subject_id: str | None, name: str, description: str
    ) -> None:
        user_id = self._require_user()
        if user_id is None:
            return
        try:
            self.model.save_subject(user_id, subject_id, name, description)
        except ValueError as error:
            self._notify(str(error))
            return
        except Exception:
            logging.exception("Falha ao salvar uma matéria.")
            self._notify("Não foi possível salvar a matéria. Tente novamente.")
            return
        if self._load_dashboard():
            self._notify("Matéria salva.")

    def delete_subject(self, subject_id: str) -> None:
        user_id = self._require_user()
        if user_id is None:
            return
        try:
            self.model.delete_subject(user_id, subject_id)
        except ValueError as error:
            self._notify(str(error))
            return
        except Exception:
            logging.exception("Falha ao excluir uma matéria.")
            self._notify("Não foi possível excluir a matéria. Tente novamente.")
            return
        if self._load_dashboard():
            self._notify("Matéria excluída.")

    def save_task(
        self,
        task_id: str | None,
        subject_id: str,
        title: str,
        description: str,
        status: str,
        due_date: str,
    ) -> None:
        user_id = self._require_user()
        if user_id is None:
            return
        try:
            self.model.save_task(
                user_id, task_id, subject_id, title, description, status, due_date
            )
        except ValueError as error:
            self._notify(str(error))
            return
        except Exception:
            logging.exception("Falha ao salvar uma tarefa.")
            self._notify("Não foi possível salvar a tarefa. Tente novamente.")
            return
        if self._load_dashboard():
            self._notify("Tarefa salva.")

    def delete_task(self, task_id: str) -> None:
        user_id = self._require_user()
        if user_id is None:
            return
        try:
            self.model.delete_task(user_id, task_id)
        except ValueError as error:
            self._notify(str(error))
            return
        except Exception:
            logging.exception("Falha ao excluir uma tarefa.")
            self._notify("Não foi possível excluir a tarefa. Tente novamente.")
            return
        if self._load_dashboard():
            self._notify("Tarefa excluída.")
