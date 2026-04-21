#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:13.104368
Revised: 2026/04/20
"""

import flet as ft
import httpx

from app import theme
from app.client.api import APIClient


class AccountsView:
    def __init__(self, page: ft.Page, api: APIClient) -> None:
        self._page = page
        self._api = api
        self._users: list[dict] = []
        self._loading = ft.ProgressRing(width=20, height=20, color=theme.ACCENT, visible=False)
        self._empty = ft.Text("No accounts found.", color=theme.TEXT_DIM, size=13, visible=False)
        self._table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Username", color=theme.TEXT_DIM)),
                ft.DataColumn(ft.Text("Email", color=theme.TEXT_DIM)),
                ft.DataColumn(ft.Text("Role", color=theme.TEXT_DIM)),
                ft.DataColumn(ft.Text("Approved", color=theme.TEXT_DIM)),
                ft.DataColumn(ft.Text("Active", color=theme.TEXT_DIM)),
                ft.DataColumn(ft.Text("Actions", color=theme.TEXT_DIM)),
            ],
            rows=[],
            border=ft.border.all(1, theme.BORDER),
            border_radius=6,
            bgcolor=theme.SURFACE,
        )

    def _load(self) -> None:
        self._loading.visible = True
        self._page.update()
        try:
            self._users = self._api.get_users()
        except Exception:
            self._users = []
            self._show_snack("Could not load accounts.", error=True)
        finally:
            self._loading.visible = False
        self._render()

    def _render(self) -> None:
        self._table.rows.clear()
        self._empty.visible = not self._users
        self._table.visible = bool(self._users)
        for u in self._users:
            actions: list[ft.Control] = []
            if not u["is_approved"]:
                actions.append(
                    ft.TextButton(
                        "Approve",
                        on_click=lambda e, uid=u["id"]: self._approve(uid),
                        style=ft.ButtonStyle(color=theme.SUCCESS),
                    )
                )
            actions.append(
                ft.TextButton(
                    "Reset Pwd",
                    on_click=lambda e, uid=u["id"]: self._open_reset_password_dialog(uid),
                    style=ft.ButtonStyle(color=theme.WARNING),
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
            self._table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(u["username"], color=theme.TEXT)),
                        ft.DataCell(ft.Text(u["email"], color=theme.TEXT)),
                        ft.DataCell(ft.Text(u["role"], color=theme.TEXT)),
                        ft.DataCell(
                            ft.Text(
                                "Yes" if u["is_approved"] else "No",
                                color=theme.SUCCESS if u["is_approved"] else theme.WARNING,
                            )
                        ),
                        ft.DataCell(
                            ft.Text(
                                "Yes" if u["is_active"] else "No",
                                color=theme.TEXT if u["is_active"] else theme.ERROR,
                            )
                        ),
                        ft.DataCell(ft.Row(actions)),
                    ]
                )
            )
        self._page.update()

    def _approve(self, user_id: int) -> None:
        try:
            self._api.approve_user(user_id)
            self._load()
        except Exception:
            self._show_snack("Could not approve user.", error=True)

    def _deactivate(self, user_id: int) -> None:
        try:
            self._api.deactivate_user(user_id)
            self._load()
        except Exception:
            self._show_snack("Could not deactivate user.", error=True)

    def _open_reset_password_dialog(self, user_id: int) -> None:
        new_f = ft.TextField(
            label="New password", password=True, can_reveal_password=True, **theme.input_style()
        )
        err = ft.Text("", color=theme.ERROR, size=12)

        def submit(e: ft.ControlEvent) -> None:
            if not new_f.value:
                err.value = "Password is required."
                self._page.update()
                return
            try:
                self._api.reset_user_password(user_id, new_f.value)
                dlg.open = False
                self._show_snack("Password reset.")
            except httpx.HTTPStatusError as ex:
                err.value = ex.response.json().get("detail", "Error resetting password.")
            self._page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Reset Password", color=theme.TEXT),
            bgcolor=theme.SURFACE,
            content=ft.Column([new_f, err], tight=True),
            actions=[
                ft.TextButton(
                    "Cancel",
                    on_click=lambda e: (setattr(dlg, "open", False), self._page.update()),
                ),
                ft.ElevatedButton(
                    "Reset", on_click=submit, bgcolor=theme.WARNING, color=theme.BG
                ),
            ],
        )
        self._page.overlay.append(dlg)
        dlg.open = True
        self._page.update()

    def _open_create_dialog(self, e: ft.ControlEvent) -> None:
        username_f = ft.TextField(label="Username", **theme.input_style())
        email_f = ft.TextField(label="Email", **theme.input_style())
        password_f = ft.TextField(
            label="Password", password=True, can_reveal_password=True, **theme.input_style()
        )
        role_dd = ft.Dropdown(
            label="Role",
            options=[
                ft.dropdown.Option("teacher", "Teacher"),
                ft.dropdown.Option("admin", "Admin"),
            ],
            value="teacher",
            bgcolor=theme.SURFACE,
            color=theme.TEXT,
        )
        approve_cb = ft.Checkbox(
            label="Approve immediately", value=True, active_color=theme.ACCENT
        )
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
                    role_dd.value or "teacher",
                    approve_cb.value or False,
                )
                dlg.open = False
                self._load()
            except httpx.HTTPStatusError as ex:
                err.value = ex.response.json().get("detail", "Error.")
            self._page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Create Account", color=theme.TEXT),
            bgcolor=theme.SURFACE,
            content=ft.Column(
                [username_f, email_f, password_f, role_dd, approve_cb, err], tight=True
            ),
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
                        ft.Text(
                            "Accounts",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=theme.TEXT,
                        ),
                        ft.IconButton(
                            icon=ft.Icons.PERSON_ADD,
                            icon_color=theme.ACCENT,
                            on_click=self._open_create_dialog,
                        ),
                        self._loading,
                    ]
                ),
                self._empty,
                self._table,
            ],
        )
