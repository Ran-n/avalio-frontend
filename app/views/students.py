#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:13.803744
Revised: 2026/04/20
"""

import flet as ft
import httpx

from app import theme
from app.client.api import APIClient
from app.components.preview_panel import PreviewPanel


class StudentsView:
    def __init__(self, page: ft.Page, api: APIClient) -> None:
        self._page = page
        self._api = api
        self._students: list[dict] = []
        self._list_view = ft.ListView(expand=True, spacing=4)
        self._preview = PreviewPanel()
        self._selected: dict | None = None
        self._loading = ft.ProgressRing(width=20, height=20, color=theme.ACCENT, visible=False)

    # ── Data ─────────────────────────────────────────────────────────────────

    def _load(self) -> None:
        self._loading.visible = True
        self._page.update()
        try:
            self._students = self._api.get_students()
        except Exception:
            self._students = []
            self._show_snack("Could not load students.", error=True)
        finally:
            self._loading.visible = False
        self._render_list()

    def _render_list(self) -> None:
        self._list_view.controls.clear()
        if not self._students:
            self._list_view.controls.append(
                ft.Text("No students yet.", color=theme.TEXT_DIM, size=13)
            )
        else:
            for s in self._students:
                name = f"{s['first_name']} {s['last_name']}"
                code = s.get("student_code") or "—"
                self._list_view.controls.append(
                    ft.ListTile(
                        title=ft.Text(name, color=theme.TEXT),
                        subtitle=ft.Text(code, color=theme.TEXT_DIM, size=12),
                        on_click=lambda e, student=s: self._show_preview(student),
                        bgcolor=theme.SURFACE,
                    )
                )
        self._page.update()

    # ── Preview ───────────────────────────────────────────────────────────────

    def _show_preview(self, student: dict) -> None:
        self._selected = student
        name = f"{student['first_name']} {student['last_name']}"
        self._preview.show(
            title=name,
            rows=[
                ("Code", student.get("student_code") or "—"),
                ("Active", "Yes" if student["is_active"] else "No"),
                ("Created", student["created_at"][:10]),
            ],
            actions=[
                ft.TextButton(
                    "Edit",
                    style=ft.ButtonStyle(color=theme.ACCENT),
                    on_click=lambda e, s=student: self._open_edit_dialog(s),
                ),
                ft.TextButton(
                    "Archive",
                    style=ft.ButtonStyle(color=theme.ERROR),
                    on_click=lambda e, s=student: self._archive(s),
                ),
            ],
        )
        self._page.update()

    # ── Edit dialog ───────────────────────────────────────────────────────────

    def _open_edit_dialog(self, student: dict) -> None:
        fn = ft.TextField(
            label="First name", value=student["first_name"], **theme.input_style()
        )
        ln = ft.TextField(
            label="Last name", value=student["last_name"], **theme.input_style()
        )
        code = ft.TextField(
            label="Student code (optional)",
            value=student.get("student_code") or "",
            **theme.input_style(),
        )
        err = ft.Text("", color=theme.ERROR, size=12)

        def submit(e: ft.ControlEvent) -> None:
            if not fn.value or not ln.value:
                err.value = "First and last name are required."
                self._page.update()
                return
            try:
                self._api.update_student(
                    student["id"],
                    first_name=fn.value.strip(),
                    last_name=ln.value.strip(),
                    student_code=code.value.strip() or None,
                )
                dlg.open = False
                self._load()
            except httpx.HTTPStatusError as ex:
                err.value = ex.response.json().get("detail", "Error updating student.")
            self._page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Edit Student", color=theme.TEXT),
            bgcolor=theme.SURFACE,
            content=ft.Column([fn, ln, code, err], tight=True),
            actions=[
                ft.TextButton(
                    "Cancel",
                    on_click=lambda e: (setattr(dlg, "open", False), self._page.update()),
                ),
                ft.ElevatedButton(
                    "Save", on_click=submit, bgcolor=theme.ACCENT, color=theme.BG
                ),
            ],
        )
        self._page.overlay.append(dlg)
        dlg.open = True
        self._page.update()

    # ── Archive ───────────────────────────────────────────────────────────────

    def _archive(self, student: dict) -> None:
        name = f"{student['first_name']} {student['last_name']}"

        def confirm(e: ft.ControlEvent) -> None:
            dlg.open = False
            self._page.update()
            try:
                self._api.archive_student(student["id"])
                self._preview.hide()
                self._show_snack(f"{name} archived.")
                self._load()
            except httpx.HTTPStatusError as ex:
                self._show_snack(
                    ex.response.json().get("detail", "Error archiving student."), error=True
                )

        dlg = ft.AlertDialog(
            title=ft.Text("Archive student?", color=theme.TEXT),
            bgcolor=theme.SURFACE,
            content=ft.Text(
                f"Archive {name}? They will no longer appear in lists.",
                color=theme.TEXT_DIM,
            ),
            actions=[
                ft.TextButton(
                    "Cancel",
                    on_click=lambda e: (setattr(dlg, "open", False), self._page.update()),
                ),
                ft.ElevatedButton(
                    "Archive", on_click=confirm, bgcolor=theme.ERROR, color=theme.TEXT
                ),
            ],
        )
        self._page.overlay.append(dlg)
        dlg.open = True
        self._page.update()

    # ── Create dialog ─────────────────────────────────────────────────────────

    def _open_create_dialog(self, e: ft.ControlEvent) -> None:
        fn = ft.TextField(label="First name", **theme.input_style())
        ln = ft.TextField(label="Last name", **theme.input_style())
        code = ft.TextField(label="Student code (optional)", **theme.input_style())
        err = ft.Text("", color=theme.ERROR, size=12)

        def submit(e: ft.ControlEvent) -> None:
            if not fn.value or not ln.value:
                err.value = "First and last name are required."
                self._page.update()
                return
            try:
                self._api.create_student(
                    fn.value.strip(), ln.value.strip(), code.value.strip() or None
                )
                dlg.open = False
                self._load()
            except httpx.HTTPStatusError as ex:
                err.value = ex.response.json().get("detail", "Error creating student.")
            self._page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Add Student", color=theme.TEXT),
            bgcolor=theme.SURFACE,
            content=ft.Column([fn, ln, code, err], tight=True),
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

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _show_snack(self, message: str, error: bool = False) -> None:
        self._page.snack_bar = ft.SnackBar(
            ft.Text(message, color=theme.TEXT),
            bgcolor=theme.ERROR if error else theme.SURFACE,
        )
        self._page.snack_bar.open = True
        self._page.update()

    # ── Build ─────────────────────────────────────────────────────────────────

    def build(self) -> ft.Control:
        return ft.Row(
            expand=True,
            controls=[
                ft.Column(
                    expand=True,
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text(
                                    "Students",
                                    size=18,
                                    weight=ft.FontWeight.BOLD,
                                    color=theme.TEXT,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.ADD,
                                    icon_color=theme.ACCENT,
                                    on_click=self._open_create_dialog,
                                ),
                                self._loading,
                            ]
                        ),
                        self._list_view,
                    ],
                ),
                self._preview.build(),
            ],
        )
