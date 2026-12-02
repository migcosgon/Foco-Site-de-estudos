import base64
import binascii
import json
import logging
import os

import flet as ft
from dotenv import load_dotenv
from supabase import Client, create_client

from controllers.app_controller import AppController


def _is_service_role_key(key: str) -> bool:
    if key.lower().startswith("sb_secret_") or "service_role" in key.lower():
        return True
    segments = key.split(".")
    if len(segments) != 3:
        return False
    payload = segments[1]
    padded_payload = payload + "=" * (-len(payload) % 4)
    try:
        claims = json.loads(base64.urlsafe_b64decode(padded_payload).decode("utf-8"))
    except (binascii.Error, UnicodeDecodeError, json.JSONDecodeError):
        return False
    return isinstance(claims, dict) and claims.get("role") == "service_role"


def create_supabase_client() -> Client:
    load_dotenv()
    url = os.environ.get("SUPABASE_URL", "").strip()
    key = os.environ.get("SUPABASE_KEY", "").strip()
    if not url or not key:
        raise RuntimeError(
            "Configure SUPABASE_URL e SUPABASE_KEY no arquivo .env "
            "ou nas variáveis de ambiente da hospedagem."
        )
    if not url.startswith("https://") or ".supabase.co" not in url:
        raise RuntimeError("SUPABASE_URL deve ser a URL HTTPS base do projeto Supabase.")
    if _is_service_role_key(key):
        raise RuntimeError("Use somente a chave pública (publishable/anon) do Supabase.")
    return create_client(url.rstrip("/"), key)


def main(page: ft.Page) -> None:
    page.title = "Foco — Organizador de estudos"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F3F6FB"
    page.padding = 20
    page.window_min_width = 360
    page.window_min_height = 600

    try:
        client = create_supabase_client()
    except RuntimeError as error:
        logging.error("%s", error)
        page.add(
            ft.Container(
                content=ft.Column(
                    [
                        ft.Text("Configuração necessária", size=24, weight=ft.FontWeight.BOLD),
                        ft.Text(str(error), size=15),
                    ],
                    tight=True,
                    spacing=12,
                ),
                alignment=ft.alignment.center,
                expand=True,
            )
        )
        return

    AppController(page, client).start()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    port = int(os.environ.get("PORT", "8080"))
    ft.app(main, view=ft.AppView.WEB_BROWSER, host="0.0.0.0", port=port)
