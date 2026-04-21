#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:12.731319
Revised: 2026/04/20
"""

from typing import Callable

import flet as ft
import httpx

from app import theme
from app.client.api import APIClient


class Sidebar:
    def __init__(
        self,
        on_navigate: Callable[[str], None],
        on_logout: Callable[[], None],
        page: ft.Page,
        api: APIClient,
        is_admin: bool = False,
    ) -> None:
        self._on_navigate = on_navigate
        self._on_logout = on_logout
        self._page = page
        self._api = api
        self._is_admin = is_admin

    def _nav_btn(self, label: str, key: str) -> ft.TextButton:
        return ft.TextButton(
            label,
            on_click=lambda e, k=key: self._on_navigate(k),
            style=ft.ButtonStyle(color=theme.TEXT),
        )

    def _open_change_password(self, e: ft.ControlEvent) -> None:
        current_f = ft.TextField(
            label="Current password", password=True, can_reveal_password=True, **theme.input_style()
        )
        new_f = ft.TextField(
            label="New password", password=True, can_reveal_password=True, **theme.input_style()
        )
        confirm_f = ft.TextField(
            label="Confirm new password", password=True, can_reveal_password=True, **theme.input_style()
        )
        err = ft.Text("", color=theme.ERROR, size=12)

        def submit(e: ft.ControlEvent) -> None:
            if not current_f.value or not new_f.value:
                err.value = "All fields are required."
                self._page.update()
                return
            if new_f.value != confirm_f.value:
                err.value = "New passwords do not match."
                self._page.update()
                return
            try:
                self._api.change_password(current_f.value, new_f.value)
                dlg.open = False
                self._page.snack_bar = ft.SnackBar(
                    ft.Text("Password changed.", color=theme.TEXT), bgcolor=theme.SURFACE
                )
                self._page.snack_bar.open = True
            except httpx.HTTPStatusError as ex:
                err.value = ex.response.json().get("detail", "Error changing password.")
            self._page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Change Password", color=theme.TEXT),
            bgcolor=theme.SURFACE,
            content=ft.Column([current_f, new_f, confirm_f, err], tight=True),
            actions=[
                ft.TextButton(
                    "Cancel",
                    on_click=lambda e: (setattr(dlg, "open", False), self._page.update()),
                ),
                ft.ElevatedButton(
                    "Change", on_click=submit, bgcolor=theme.ACCENT, color=theme.BG
                ),
            ],
        )
        self._page.overlay.append(dlg)
        dlg.open = True
        self._page.update()

    def build(self) -> ft.Control:
        controls: list[ft.Control] = [
            ft.Row(
                controls=[
                    ft.Image(src="icon.png", width=28, height=28),
                    ft.Text(
                        "Avaliario",
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=theme.ACCENT,
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Divider(height=16, color=theme.BORDER),
            self._nav_btn("Students", "students"),
            self._nav_btn("Teachers", "teachers"),
            self._nav_btn("Centers", "centers"),
            self._nav_btn("Evaluations", "evaluations"),
        ]

        if self._is_admin:
            controls += [
                ft.Divider(height=8, color=theme.BORDER),
                ft.Text("Admin", size=11, color=theme.TEXT_DIM),
                self._nav_btn("Accounts", "accounts"),
                self._nav_btn("Audit Log", "audit"),
            ]

        controls += [
            ft.Divider(height=8, color=theme.BORDER),
            ft.TextButton(
                "Change Password",
                on_click=self._open_change_password,
                style=ft.ButtonStyle(color=theme.TEXT_DIM),
            ),
            ft.TextButton(
                "Log out",
                on_click=lambda e: self._on_logout(),
                style=ft.ButtonStyle(color=theme.ERROR),
            ),
        ]

        return ft.Container(
            width=180,
            bgcolor=theme.SURFACE,
            padding=ft.padding.symmetric(vertical=24, horizontal=12),
            content=ft.Column(
                expand=True,
                controls=controls,
            ),
        )
