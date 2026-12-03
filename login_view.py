import flet as ft


def render_login(
    page: ft.Page,
    on_login,
    on_register,
    on_resend,
    notice: str | None = None,
    email_value: str = "",
) -> ft.Control:
    email = ft.TextField(
        label="E-mail pessoal ou institucional",
        hint_text="aluno@instituicao.edu.br",
        value=email_value,
        keyboard_type=ft.KeyboardType.EMAIL,
        max_length=254,
        helper_text="Use um endereço que você consiga acessar para confirmar a conta.",
        border_radius=10,
    )
    password = ft.TextField(
        label="Senha",
        password=True,
        can_reveal_password=True,
        max_length=128,
        border_radius=10,
    )
    message = ft.Text(notice or "", color="#A33A32", size=13)

    def submit_login(_event) -> None:
        on_login(email.value or "", password.value or "")

    def submit_register(_event) -> None:
        on_register(email.value or "", password.value or "")

    def submit_resend(_event) -> None:
        on_resend(email.value or "")

    viewport_width = getattr(page, "width", None)
    card_width = (
        min(460, max(280, viewport_width - 40))
        if isinstance(viewport_width, (int, float))
        else 460
    )
    card = ft.Container(
        content=ft.Column(
            [
                ft.Text("FOCO", size=14, weight=ft.FontWeight.BOLD, color="#356AE6"),
                ft.Text("Seus estudos, no ritmo certo.", size=26, weight=ft.FontWeight.BOLD),
                ft.Text(
                    "Organize matérias, acompanhe tarefas e veja seu progresso.",
                    size=14,
                    color="#5F6B7A",
                ),
                email,
                password,
                message,
                ft.Row(
                    [
                        ft.FilledButton(
                            "Entrar",
                            on_click=submit_login,
                            style=ft.ButtonStyle(
                                bgcolor="#356AE6",
                                color="#FFFFFF",
                                shape=ft.RoundedRectangleBorder(radius=10),
                            ),
                            expand=True,
                        ),
                        ft.OutlinedButton(
                            "Criar conta",
                            on_click=submit_register,
                            style=ft.ButtonStyle(
                                shape=ft.RoundedRectangleBorder(radius=10)
                            ),
                            expand=True,
                        ),
                    ],
                    spacing=10,
                ),
                ft.TextButton(
                    "Reenviar confirmação de e-mail",
                    on_click=submit_resend,
                ),
                ft.Text(
                    "Use sua conta pessoal. Seus dados ficam privados.",
                    size=12,
                    color="#778393",
                    text_align=ft.TextAlign.CENTER,
                ),
            ],
            spacing=16,
            tight=True,
        ),
        width=card_width,
        padding=32,
        bgcolor="#FFFFFF",
        border_radius=18,
        shadow=ft.BoxShadow(
            blur_radius=22,
            spread_radius=1,
            color="#172B4D14",
            offset=ft.Offset(0, 8),
        ),
    )
    return ft.Container(
        content=card,
        alignment=ft.alignment.center,
        expand=True,
    )
