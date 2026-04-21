#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/20
Revised: 2026/04/20
"""

import flet as ft
import httpx

from app import theme
from app.client.api import APIClient


def _initials(username: str) -> str:
    parts = username.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[-1][0]).upper()
    return username[:2].upper()


def _avatar(username: str) -> ft.Control:
    return ft.CircleAvatar(
        content=ft.Text(_initials(username), size=18, weight=ft.FontWeight.BOLD, color=theme.BG),
        bgcolor=theme.ACCENT,
        radius=28,
    )


class TeachersView:
    def __init__(self, page: ft.Page, api: APIClient) -> None:
        self._page = page
        self._api = api
        self._teachers: list[dict] = []
        self._loading = ft.ProgressRing(width=20, height=20, color=theme.ACCENT, visible=False)
        self._empty = ft.Text("No teachers yet.", color=theme.TEXT_DIM, size=13, visible=False)
        self._grid = ft.Row(wrap=True, spacing=12, run_spacing=12)

    def _load(self) -> None:
        self._loading.visible = True
        self._page.update()
        try:
            all_users = self._api.get_users()
            self._teachers = [u for u in all_users if u["role"] == "teacher"]
        except Exception:
            self._teachers = []
            self._show_snack("Could not load teachers.", error=True)
        finally:
            self._loading.visible = False
        self._render()

    def _render(self) -> None:
        self._grid.controls.clear()
        self._empty.visible = not self._teachers
        for u in self._teachers:
            self._grid.controls.append(self._teacher_card(u))
        self._page.update()

    def _teacher_card(self, u: dict) -> ft.Control:
        status_color = theme.SUCCESS if u["is_active"] and u["is_approved"] else theme.WARNING if not u["is_approved"] else theme.ERROR
        status_label = "Active" if u["is_active"] and u["is_approved"] else "Pending" if not u["is_approved"] else "Inactive"

        return ft.Container(
            width=200,
            bgcolor=theme.SURFACE,
            border_radius=10,
            border=ft.border.all(1, theme.BORDER),
            padding=16,
            content=ft.Column(
                [
                    ft.Row([_avatar(u["username"])], alignment=ft.MainAxisAlignment.CENTER),
                    ft.Text(
                        u["username"],
                        size=14,
                        weight=ft.FontWeight.BOLD,
                        color=theme.TEXT,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Text(
                        u["email"],
                        size=11,
                        color=theme.TEXT_DIM,
                        text_align=ft.TextAlign.CENTER,
                    ),
                    ft.Container(
                        content=ft.Text(status_label, size=11, color=status_color),
                        bgcolor=f"{status_color}22",
                        border_radius=20,
                        padding=ft.padding.symmetric(horizontal=10, vertical=3),
                        alignment=ft.Alignment(0, 0),
                    ),
                    ft.Row(
                        self._card_actions(u),
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=4,
                    ),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
            ),
        )

    def _card_actions(self, u: dict) -> list[ft.Control]:
        actions: list[ft.Control] = []
        if not u["is_approved"]:
            actions.append(
                ft.TextButton(
                    "Approve",
                    on_click=lambda e, uid=u["id"]: self._approve(uid),
                    style=ft.ButtonStyle(color=theme.SUCCESS),
                )
            )
        if u["is_active"]:
            actions.append(
                ft.TextButton(
                    "Deactivate",
                    on_click=lambda e, uid=u["id"]: self._deactivate(uid),
                    style=ft.ButtonStyle(color=theme.ERROR),
                )
            )
        return actions

    def _approve(self, user_id: int) -> None:
        try:
            self._api.approve_user(user_id)
            self._load()
        except Exception:
            self._show_snack("Could not approve teacher.", error=True)

    def _deactivate(self, user_id: int) -> None:
        try:
            self._api.deactivate_user(user_id)
            self._load()
        except Exception:
            self._show_snack("Could not deactivate teacher.", error=True)

    def _open_create_dialog(self, e: ft.ControlEvent) -> None:
        username_f = ft.TextField(label="Username", **theme.input_style())
        email_f = ft.TextField(label="Email", **theme.input_style())
        password_f = ft.TextField(
            label="Password", password=True, can_reveal_password=True, **theme.input_style()
        )
        approve_cb = ft.Checkbox(label="Approve immediately", value=True, active_color=theme.ACCENT)
        err = ft.Text("", color=theme.ERROR, size=12)

        def submit(e: ft.ControlEvent) -> None:
            if not username_f.value or not email_f.value or not password_f.value:
                err.value = "All fields are required."
                self._page.update()
                return
            try:
                self._api.create_user(
                    username_f.value.strip(),
                    email_f.value.strip(),
                    password_f.value,
                    role="teacher",
                    is_approved=approve_cb.value or False,
                )
                dlg.open = False
                self._load()
            except httpx.HTTPStatusError as ex:
                err.value = ex.response.json().get("detail", "Error.")
            self._page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Add Teacher", color=theme.TEXT),
            bgcolor=theme.SURFACE,
            content=ft.Column([username_f, email_f, password_f, approve_cb, err], tight=True),
            actions=[
                ft.TextButton(
                    "Cancel",
                    on_click=lambda e: (setattr(dlg, "open", False), self._page.update()),
                ),
                ft.ElevatedButton(
                    "Create", on_click=submit, bgcolor=theme.ACCENT, color=theme.BG
                ),
            ],
        )
        self._page.overlay.append(dlg)
        dlg.open = True
        self._page.update()

    def _show_snack(self, message: str, error: bool = False) -> None:
        self._page.snack_bar = ft.SnackBar(
            ft.Text(message, color=theme.TEXT),
            bgcolor=theme.ERROR if error else theme.SURFACE,
        )
        self._page.snack_bar.open = True
        self._page.update()

    def build(self) -> ft.Control:
        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            controls=[
                ft.Row(
                    controls=[
                        ft.Text("Teachers", size=18, weight=ft.FontWeight.BOLD, color=theme.TEXT),
                        ft.IconButton(
                            icon=ft.Icons.PERSON_ADD,
                            icon_color=theme.ACCENT,
                            on_click=self._open_create_dialog,
                        ),
                        self._loading,
                    ]
                ),
                self._empty,
                self._grid,
            ],
        )
