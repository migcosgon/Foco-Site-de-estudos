from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Any

import flet as ft

if TYPE_CHECKING:
    from controllers.app_controller import AppController


STATUS_OPTIONS = ["Pendente", "Em andamento", "Concluída"]


def _confirm(
    page: ft.Page, title: str, message: str, on_confirm
) -> None:
    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text(title),
        content=ft.Text(message),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _event: page.close(dialog)),
            ft.FilledButton(
                "Excluir",
                on_click=lambda _event: (page.close(dialog), on_confirm()),
                style=ft.ButtonStyle(bgcolor="#B53B35", color="#FFFFFF"),
            ),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    page.open(dialog)


def _subject_dialog(
    page: ft.Page,
    controller: AppController,
    subject: dict[str, Any] | None = None,
) -> None:
    viewport_width = getattr(page, "width", None)
    content_width = (
        min(420, max(240, viewport_width - 80))
        if isinstance(viewport_width, (int, float))
        else 420
    )
    name = ft.TextField(
        label="Nome da matéria",
        value=subject["nome"] if subject else "",
        max_length=60,
    )
    description = ft.TextField(
        label="Descrição (opcional)",
        value=subject["descricao"] if subject else "",
        max_length=240,
        multiline=True,
        min_lines=2,
        max_lines=4,
    )
    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Editar matéria" if subject else "Nova matéria"),
        content=ft.Column([name, description], tight=True, width=content_width),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _event: page.close(dialog)),
            ft.FilledButton(
                "Salvar",
                on_click=lambda _event: (
                    page.close(dialog),
                    controller.save_subject(
                        str(subject["id"]) if subject else None,
                        name.value or "",
                        description.value or "",
                    ),
                ),
            ),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    page.open(dialog)


def _task_dialog(
    page: ft.Page,
    controller: AppController,
    subjects: list[dict[str, Any]],
    task: dict[str, Any] | None = None,
) -> None:
    viewport_width = getattr(page, "width", None)
    content_width = (
        min(440, max(240, viewport_width - 80))
        if isinstance(viewport_width, (int, float))
        else 440
    )
    title = ft.TextField(
        label="O que você precisa fazer?",
        value=task["titulo"] if task else "",
        max_length=100,
    )
    description = ft.TextField(
        label="Anotações (opcional)",
        value=task["descricao"] if task else "",
        max_length=500,
        multiline=True,
        min_lines=2,
        max_lines=4,
    )
    subject = ft.Dropdown(
        label="Matéria",
        value=str(task["materia_id"]) if task else None,
        options=[
            ft.dropdown.Option(key=str(item["id"]), text=item["nome"])
            for item in subjects
        ],
        disabled=not subjects,
    )
    status = ft.Dropdown(
        label="Status",
        value=task["status"] if task else "Pendente",
        options=[ft.dropdown.Option(item, item) for item in STATUS_OPTIONS],
    )
    due_date = ft.TextField(
        label="Prazo (AAAA-MM-DD, opcional)",
        hint_text="2026-12-31",
        value=task["data_limite"] or "" if task else "",
    )
    fields: list[ft.Control] = [title, description, subject, status, due_date]
    if not subjects:
        fields.append(
            ft.Text(
                "Cadastre uma matéria antes de criar tarefas.",
                size=13,
                color="#A33A32",
            )
        )
    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Editar tarefa" if task else "Nova tarefa"),
        content=ft.Column(
            fields, tight=True, width=content_width, scroll=ft.ScrollMode.AUTO
        ),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _event: page.close(dialog)),
            ft.FilledButton(
                "Salvar",
                disabled=not subjects,
                on_click=lambda _event: (
                    page.close(dialog),
                    controller.save_task(
                        str(task["id"]) if task else None,
                        subject.value or "",
                        title.value or "",
                        description.value or "",
                        status.value or "",
                        due_date.value or "",
                    ),
                ),
            ),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    page.open(dialog)


def _section_header(title: str, detail: str, action: ft.Control | None = None) -> ft.Control:
    controls = [
        ft.Column(
            [
                ft.Text(title, size=20, weight=ft.FontWeight.BOLD, color="#18243A"),
                ft.Text(detail, size=13, color="#6D7888"),
            ],
            spacing=3,
            expand=True,
        )
    ]
    if action is not None:
        controls.append(action)
    return ft.Row(controls, alignment=ft.MainAxisAlignment.SPACE_BETWEEN)


def render_dashboard(
    page: ft.Page,
    controller: AppController,
    profile: dict[str, Any],
    subjects: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    error_message: str | None = None,
) -> ft.Control:
    subject_names = {str(item["id"]): item["nome"] for item in subjects}
    profile_name = profile.get("nome", "")

    subject_rows: list[ft.Control] = []
    for subject in subjects:
        subject_id = str(subject["id"])
        subject_rows.append(
            ft.Container(
                content=ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(subject["nome"], weight=ft.FontWeight.W_600),
                                ft.Text(
                                    subject.get("descricao") or "Sem descrição",
                                    size=12,
                                    color="#6D7888",
                                ),
                            ],
                            spacing=3,
                            expand=True,
                        ),
                        ft.TextButton(
                            "Editar",
                            on_click=lambda _event, item=subject: _subject_dialog(
                                page, controller, item
                            ),
                        ),
                        ft.TextButton(
                            "Excluir",
                            on_click=lambda _event, item_id=subject_id: _confirm(
                                page,
                                "Excluir matéria?",
                                "As tarefas ligadas a esta matéria também serão excluídas.",
                                lambda: controller.delete_subject(item_id),
                            ),
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=ft.padding.symmetric(vertical=8, horizontal=10),
                border=ft.border.only(bottom=ft.BorderSide(1, "#E8EDF4")),
            )
        )
    if not subject_rows:
        subject_rows.append(
            ft.Text("Adicione sua primeira matéria para começar.", color="#6D7888")
        )

    task_rows: list[ft.Control] = []
    for task in tasks:
        task_id = str(task["id"])
        due = task.get("data_limite")
        details = [subject_names.get(str(task["materia_id"]), "Matéria removida")]
        if due:
            details.append(f"Prazo: {due}")
        details.append(task["status"])
        task_rows.append(
            ft.Container(
                content=ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(task["titulo"], weight=ft.FontWeight.W_600),
                                ft.Text(
                                    " · ".join(details),
                                    size=12,
                                    color="#6D7888",
                                ),
                                *(
                                    [ft.Text(task["descricao"], size=13)]
                                    if task.get("descricao")
                                    else []
                                ),
                            ],
                            spacing=4,
                            expand=True,
                        ),
                        ft.TextButton(
                            "Editar",
                            on_click=lambda _event, item=task: _task_dialog(
                                page, controller, subjects, item
                            ),
                        ),
                        ft.TextButton(
                            "Excluir",
                            on_click=lambda _event, item_id=task_id: _confirm(
                                page,
                                "Excluir tarefa?",
                                "Esta ação não pode ser desfeita.",
                                lambda: controller.delete_task(item_id),
                            ),
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=ft.padding.symmetric(vertical=10, horizontal=10),
                border=ft.border.only(bottom=ft.BorderSide(1, "#E8EDF4")),
            )
        )
    if not task_rows:
        task_rows.append(
            ft.Text("Nenhuma tarefa ainda. Crie uma para organizar sua rotina.", color="#6D7888")
        )

    profile_field = ft.TextField(
        label="Seu nome",
        value=profile_name,
        max_length=80,
        expand=True,
    )
    profile_card = ft.Container(
        content=ft.Column(
            [
                _section_header(
                    "Seu perfil",
                    "Personalize como seu nome aparece no sistema.",
                ),
                ft.Row(
                    [
                        profile_field,
                        ft.FilledButton(
                            "Salvar nome",
                            on_click=lambda _event: controller.save_profile(
                                profile_field.value or ""
                            ),
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            spacing=14,
        ),
        padding=20,
        bgcolor="#FFFFFF",
        border_radius=14,
    )
    subject_card = ft.Container(
        content=ft.Column(
            [
                _section_header(
                    "Matérias",
                    f"{len(subjects)} cadastrada(s)",
                    ft.FilledButton(
                        "Adicionar matéria",
                        on_click=lambda _event: _subject_dialog(page, controller),
                    ),
                ),
                ft.Column(subject_rows, spacing=0),
            ],
            spacing=14,
        ),
        padding=20,
        bgcolor="#FFFFFF",
        border_radius=14,
    )
    task_card = ft.Container(
        content=ft.Column(
            [
                _section_header(
                    "Minhas tarefas",
                    f"{len(tasks)} no total",
                    ft.FilledButton(
                        "Nova tarefa",
                        disabled=not subjects,
                        on_click=lambda _event: _task_dialog(
                            page, controller, subjects
                        ),
                    ),
                ),
                ft.Column(task_rows, spacing=0),
            ],
            spacing=14,
        ),
        padding=20,
        bgcolor="#FFFFFF",
        border_radius=14,
    )

    content: list[ft.Control] = [
        ft.Row(
            [
                ft.Column(
                    [
                        ft.Text("FOCO", size=13, weight=ft.FontWeight.BOLD, color="#356AE6"),
                        ft.Text(
                            f"Olá, {profile_name or 'estudante'}!",
                            size=25,
                            weight=ft.FontWeight.BOLD,
                            color="#18243A",
                        ),
                    ],
                    spacing=2,
                    expand=True,
                ),
                ft.OutlinedButton("Sair", on_click=lambda _event: controller.logout()),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        ft.Text(
            "Um passo de cada vez: organize suas matérias e acompanhe o que falta.",
            color="#6D7888",
        ),
    ]
    if error_message:
        content.append(
            ft.Container(
                content=ft.Text(error_message, color="#8F2D28"),
                padding=14,
                bgcolor="#FCE8E6",
                border_radius=10,
            )
        )
    content.extend([profile_card, subject_card, task_card])
    viewport_width = getattr(page, "width", None)
    dashboard_width = (
        min(960, max(280, viewport_width - 40))
        if isinstance(viewport_width, (int, float))
        else 960
    )
    return ft.Container(
        content=ft.Column(content, spacing=16, scroll=ft.ScrollMode.AUTO),
        width=dashboard_width,
        padding=ft.padding.symmetric(vertical=16),
    )
