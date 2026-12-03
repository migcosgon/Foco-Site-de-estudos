from datetime import date
import re
from typing import Any
from uuid import UUID

from supabase import Client


class StudyModel:
    TASK_STATUSES = {"Pendente", "Em andamento", "Concluída"}

    def __init__(self, client: Client) -> None:
        self.client = client

    @staticmethod
    def _required_text(value: str, label: str, minimum: int, maximum: int) -> str:
        cleaned = value.strip()
        if not minimum <= len(cleaned) <= maximum:
            raise ValueError(f"{label} deve ter entre {minimum} e {maximum} caracteres.")
        return cleaned

    @staticmethod
    def _optional_text(value: str, label: str, maximum: int) -> str:
        cleaned = value.strip()
        if len(cleaned) > maximum:
            raise ValueError(f"{label} deve ter no máximo {maximum} caracteres.")
        return cleaned

    @staticmethod
    def _validate_id(value: str, label: str) -> str:
        try:
            return str(UUID(value))
        except (ValueError, TypeError, AttributeError) as error:
            raise ValueError(f"{label} inválida.") from error

    @staticmethod
    def _validate_due_date(value: str) -> str | None:
        cleaned = value.strip()
        if not cleaned:
            return None
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", cleaned) is None:
            raise ValueError("A data deve estar no formato AAAA-MM-DD.")
        try:
            return date.fromisoformat(cleaned).isoformat()
        except ValueError as error:
            raise ValueError("A data deve estar no formato AAAA-MM-DD.") from error

    @staticmethod
    def _validate_status(value: str) -> str:
        if value not in StudyModel.TASK_STATUSES:
            raise ValueError("Selecione um status válido.")
        return value

    def get_or_create_profile(self, user_id: str, email: str) -> dict[str, Any]:
        existing = (
            self.client.table("perfis")
            .select("id,user_id,nome,criado_em")
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )
        if existing is not None and existing.data:
            return existing.data

        suggested_name = email.partition("@")[0].strip()[:80]
        if len(suggested_name) < 2:
            suggested_name = "Estudante"
        self.client.table("perfis").insert(
            {"user_id": user_id, "nome": suggested_name}
        ).execute()
        created = (
            self.client.table("perfis")
            .select("id,user_id,nome,criado_em")
            .eq("user_id", user_id)
            .single()
            .execute()
        )
        return created.data

    def update_profile(self, user_id: str, name: str) -> None:
        cleaned_name = self._required_text(name, "O nome", 2, 80)
        self.client.table("perfis").update({"nome": cleaned_name}).eq(
            "user_id", user_id
        ).execute()

    def list_subjects(self, user_id: str) -> list[dict[str, Any]]:
        response = (
            self.client.table("materias")
            .select("id,nome,descricao,criado_em")
            .eq("user_id", user_id)
            .order("nome")
            .execute()
        )
        return response.data

    def save_subject(
        self, user_id: str, subject_id: str | None, name: str, description: str
    ) -> None:
        cleaned_name = self._required_text(name, "O nome da matéria", 2, 60)
        cleaned_description = self._optional_text(description, "A descrição", 240)
        values = {"nome": cleaned_name, "descricao": cleaned_description}
        query = self.client.table("materias")
        if subject_id:
            query.update(values).eq(
                "id", self._validate_id(subject_id, "Matéria")
            ).eq("user_id", user_id).execute()
        else:
            query.insert({"user_id": user_id, **values}).execute()

    def delete_subject(self, user_id: str, subject_id: str) -> None:
        self.client.table("materias").delete().eq(
            "id", self._validate_id(subject_id, "Matéria")
        ).eq("user_id", user_id).execute()

    def list_tasks(self, user_id: str) -> list[dict[str, Any]]:
        response = (
            self.client.table("tarefas")
            .select("id,materia_id,titulo,descricao,status,data_limite,criado_em")
            .eq("user_id", user_id)
            .order("criado_em", desc=True)
            .execute()
        )
        return response.data

    def save_task(
        self,
        user_id: str,
        task_id: str | None,
        subject_id: str,
        title: str,
        description: str,
        status: str,
        due_date: str,
    ) -> None:
        cleaned_title = self._required_text(title, "O título", 3, 100)
        cleaned_description = self._optional_text(description, "A descrição", 500)
        cleaned_subject_id = self._validate_id(subject_id, "Matéria")
        values = {
            "materia_id": cleaned_subject_id,
            "titulo": cleaned_title,
            "descricao": cleaned_description,
            "status": self._validate_status(status),
            "data_limite": self._validate_due_date(due_date),
        }
        query = self.client.table("tarefas")
        if task_id:
            query.update(values).eq(
                "id", self._validate_id(task_id, "Tarefa")
            ).eq("user_id", user_id).execute()
        else:
            query.insert({"user_id": user_id, **values}).execute()

    def delete_task(self, user_id: str, task_id: str) -> None:
        self.client.table("tarefas").delete().eq(
            "id", self._validate_id(task_id, "Tarefa")
        ).eq("user_id", user_id).execute()
