#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:13.700023
Revised: 2026/04/09 14:11:13.700023
"""

from typing import Callable

import flet as ft
import httpx

from app import theme
from app.client.api import APIClient


class LoginView:
    def __init__(self, page: ft.Page, api: APIClient, on_login: Callable[[], None]) -> None:
        self._page = page
        self._api = api
        self._on_login = on_login

    def build(self) -> ft.Control:
        username = ft.TextField(label="Username", on_submit=lambda e: do_login(e), **theme.input_style(), width=320)
        password = ft.TextField(
            label="Password",
            password=True,
            can_reveal_password=True,
            on_submit=lambda e: do_login(e),
            **theme.input_style(),
            width=320,
        )
        error_text = ft.Text("", color=theme.ERROR, size=13)

        def do_login(e: ft.ControlEvent) -> None:
            error_text.value = ""
            if not username.value or not password.value:
                error_text.value = "Username and password are required."
                self._page.update()
                return
            try:
                self._api.login(username.value.strip(), password.value)
                self._on_login()
            except httpx.HTTPStatusError as ex:
                if ex.response.status_code in (401, 403):
                    error_text.value = ex.response.json().get("detail", "Login failed.")
                else:
                    error_text.value = f"Server error ({ex.response.status_code})."
            except Exception:
                error_text.value = "Could not connect to the server."
            self._page.update()

        return ft.Container(
            bgcolor=theme.BG,
            expand=True,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
                controls=[
                    ft.Text(
                        "Avaliario",
                        size=32,
                        weight=ft.FontWeight.BOLD,
                        color=theme.ACCENT,
                    ),
                    ft.Text(
                        "Teacher Evaluation System",
                        size=14,
                        color=theme.TEXT_DIM,
                    ),
                    ft.Divider(height=24, color="transparent"),
                    username,
                    password,
                    error_text,
                    ft.Divider(height=8, color="transparent"),
                    ft.ElevatedButton(
                        "Log in",
                        width=320,
                        on_click=do_login,
                        bgcolor=theme.ACCENT,
                        color=theme.BG,
                    ),
                ],
            ),
        )
