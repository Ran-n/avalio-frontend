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
from app.components.preview_panel import PreviewPanel


class CentersView:
    def __init__(self, page: ft.Page, api: APIClient) -> None:
        self._page = page
        self._api = api
        self._classes: list[dict] = []
        self._all_students: list[dict] = []
        self._enrolled_ids: set[int] = set()
        self._selected_class: dict | None = None
        self._list_view = ft.ListView(expand=True, spacing=4)
        self._preview = PreviewPanel()
        self._enroll_col = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO)
        self._loading = ft.ProgressRing(width=20, height=20, color=theme.ACCENT, visible=False)

    # ── Data ─────────────────────────────────────────────────────────────────

    def _load(self) -> None:
        self._loading.visible = True
        self._page.update()
        try:
            self._classes = self._api.get_classes()
        except Exception:
            self._classes = []
            self._show_snack("Could not load centers.", error=True)
        try:
            self._all_students = self._api.get_students()
        except Exception:
            self._all_students = []
        finally:
            self._loading.visible = False
        self._render_list()

    def _render_list(self) -> None:
        self._list_view.controls.clear()
        if not self._classes:
            self._list_view.controls.append(
                ft.Text("No centers yet.", color=theme.TEXT_DIM, size=13)
            )
        else:
            for c in self._classes:
                self._list_view.controls.append(
                    ft.ListTile(
                        title=ft.Text(c["name"], color=theme.TEXT),
                        subtitle=ft.Text(c["year"], color=theme.TEXT_DIM, size=12),
                        on_click=lambda e, cls=c: self._show_class(cls),
                        bgcolor=theme.SURFACE,
                    )
                )
        self._page.update()

    # ── Preview ──────────────────────────────────────────────────────────────

    def _show_class(self, cls: dict) -> None:
        self._selected_class = cls
        self._preview.show(
            title=cls["name"],
            rows=[
                ("Year", cls["year"]),
                ("Teacher ID", str(cls["teacher_id"])),
                ("Created", cls["created_at"][:10]),
            ],
        )
        self._enroll_col.controls.clear()
        self._enroll_col.controls.append(
            ft.Text("Loading enrollment...", color=theme.TEXT_DIM, size=12)
        )
        self._page.update()
        self._load_enrollment(cls)

    def _load_enrollment(self, cls: dict) -> None:
        try:
            enrolled = self._api.get_class_students(cls["id"])
            self._enrolled_ids = {s["id"] for s in enrolled}
        except Exception:
            self._enrolled_ids = set()
            self._show_snack("Could not load enrollment.", error=True)
        self._render_enroll_list()

    def _render_enroll_list(self) -> None:
        self._enroll_col.controls.clear()
        self._enroll_col.controls.append(
            ft.Text("Students", color=theme.TEXT_DIM, size=11, weight=ft.FontWeight.BOLD)
        )
        if not self._all_students:
            self._enroll_col.controls.append(
                ft.Text("No students available.", color=theme.TEXT_DIM, size=12)
            )
        else:
            for s in self._all_students:
                sid = s["id"]
                name = f"{s['first_name']} {s['last_name']}"
                enrolled = sid in self._enrolled_ids
                btn = ft.TextButton(
                    "Remove" if enrolled else "Enroll",
                    on_click=(
                        (lambda e, i=sid: self._remove(i))
                        if enrolled
                        else (lambda e, i=sid: self._enroll(i))
                    ),
                    style=ft.ButtonStyle(
                        color=theme.ERROR if enrolled else theme.ACCENT
                    ),
                )
                self._enroll_col.controls.append(
                    ft.Row(
                        controls=[
                            ft.Text(name, color=theme.TEXT, size=13, expand=True),
                            btn,
                        ]
                    )
                )
        self._page.update()

    def _enroll(self, student_id: int) -> None:
        if self._selected_class is None:
            return
        try:
            self._api.add_student_to_class(self._selected_class["id"], student_id)
            self._enrolled_ids.add(student_id)
            self._render_enroll_list()
        except httpx.HTTPStatusError as ex:
            self._show_snack(ex.response.json().get("detail", "Error enrolling student."), error=True)

    def _remove(self, student_id: int) -> None:
        if self._selected_class is None:
            return
        try:
            self._api.remove_student_from_class(self._selected_class["id"], student_id)
            self._enrolled_ids.discard(student_id)
            self._render_enroll_list()
        except httpx.HTTPStatusError as ex:
            self._show_snack(ex.response.json().get("detail", "Error removing student."), error=True)

    # ── Create dialog ────────────────────────────────────────────────────────

    def _open_create_dialog(self, e: ft.ControlEvent) -> None:
        name_f = ft.TextField(label="Center name", **theme.input_style())
        year_f = ft.TextField(label="Year (e.g. 2026)", **theme.input_style())
        err = ft.Text("", color=theme.ERROR, size=12)

        def submit(e: ft.ControlEvent) -> None:
            if not name_f.value or not year_f.value:
                err.value = "Name and year are required."
                self._page.update()
                return
            try:
                self._api.create_class(name_f.value.strip(), year_f.value.strip())
                dlg.open = False
                self._load()
            except httpx.HTTPStatusError as ex:
                err.value = ex.response.json().get("detail", "Error creating center.")
            self._page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("New Center", color=theme.TEXT),
            bgcolor=theme.SURFACE,
            content=ft.Column([name_f, year_f, err], tight=True),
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
                                    "Centers",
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
                ft.Column(
                    width=300,
                    controls=[
                        self._preview.build(),
                        self._enroll_col,
                    ],
                    scroll=ft.ScrollMode.AUTO,
                ),
            ],
        )
