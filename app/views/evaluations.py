#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:13.589427
Revised: 2026/04/20
"""

import flet as ft
import httpx

from app import theme
from app.client.api import APIClient


class EvaluationsView:
    def __init__(self, page: ft.Page, api: APIClient) -> None:
        self._page = page
        self._api = api
        self._evaluations: list[dict] = []
        self._centers: dict[int, str] = {}
        self._list_view = ft.ListView(spacing=4)
        self._grade_panel = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, visible=False)
        self._selected_eval: dict | None = None

    # ── Data ─────────────────────────────────────────────────────────────────

    def _load(self) -> None:
        try:
            classes = self._api.get_classes()
            self._centers = {c["id"]: c["name"] for c in classes}
        except Exception:
            self._centers = {}
        try:
            self._evaluations = self._api.get_evaluations()
        except Exception:
            self._evaluations = []
            self._show_snack("Could not load evaluations.", error=True)
        self._render_list()

    def _render_list(self) -> None:
        self._list_view.controls.clear()
        if not self._evaluations:
            self._list_view.controls.append(
                ft.Text("No evaluations yet.", color=theme.TEXT_DIM, size=13)
            )
        else:
            for ev in self._evaluations:
                center_name = self._centers.get(ev["class_id"], f"Center {ev['class_id']}")
                self._list_view.controls.append(
                    ft.ListTile(
                        title=ft.Text(ev["title"], color=theme.TEXT),
                        subtitle=ft.Text(
                            f"{center_name} · {ev['created_at'][:10]}",
                            color=theme.TEXT_DIM,
                            size=12,
                        ),
                        on_click=lambda e, ev=ev: self._open_grade_panel(ev),
                        bgcolor=theme.SURFACE,
                    )
                )
        self._page.update()

    # ── Grade panel ───────────────────────────────────────────────────────────

    def _open_grade_panel(self, ev: dict) -> None:
        self._selected_eval = ev
        self._grade_panel.visible = True
        self._grade_panel.controls.clear()
        self._grade_panel.controls.append(
            ft.Row(
                controls=[
                    ft.Text(
                        ev["title"],
                        size=16,
                        weight=ft.FontWeight.BOLD,
                        color=theme.TEXT,
                        expand=True,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        icon_color=theme.TEXT_DIM,
                        on_click=lambda e: self._close_grade_panel(),
                    ),
                ]
            )
        )
        if ev.get("description"):
            self._grade_panel.controls.append(
                ft.Text(ev["description"], color=theme.TEXT_DIM, size=12)
            )
        self._grade_panel.controls.append(ft.Divider(color=theme.BORDER))
        self._grade_panel.controls.append(
            ft.Text("Loading grades...", color=theme.TEXT_DIM, size=12)
        )
        self._page.update()
        self._load_grade_rows(ev)

    def _load_grade_rows(self, ev: dict) -> None:
        try:
            students = self._api.get_class_students(ev["class_id"])
        except Exception:
            students = []
            self._show_snack("Could not load class students.", error=True)

        try:
            entries = self._api.get_evaluation_entries(ev["id"])
        except Exception:
            entries = []

        entries_by_student = {e["student_id"]: e for e in entries}

        # Remove "Loading..." placeholder
        if len(self._grade_panel.controls) > 3:
            self._grade_panel.controls.pop()

        if not students:
            self._grade_panel.controls.append(
                ft.Text("No students enrolled in this class.", color=theme.TEXT_DIM, size=13)
            )
            self._page.update()
            return

        self._grade_panel.controls.append(
            ft.Row(
                controls=[
                    ft.Text("Student", color=theme.TEXT_DIM, size=11, width=180),
                    ft.Text("Grade", color=theme.TEXT_DIM, size=11, width=80),
                    ft.Text("Note", color=theme.TEXT_DIM, size=11, expand=True),
                    ft.Text("", width=80),
                ],
            )
        )

        for s in students:
            entry = entries_by_student.get(s["id"])
            name = f"{s['first_name']} {s['last_name']}"
            grade_f = ft.TextField(
                value=str(entry["grade"]) if entry and entry.get("grade") is not None else "",
                width=80,
                **theme.input_style(),
                text_size=13,
                content_padding=ft.padding.symmetric(horizontal=8, vertical=4),
            )
            note_f = ft.TextField(
                value=entry.get("note") or "" if entry else "",
                expand=True,
                **theme.input_style(),
                text_size=13,
                content_padding=ft.padding.symmetric(horizontal=8, vertical=4),
            )
            save_btn = ft.TextButton(
                "Save",
                style=ft.ButtonStyle(color=theme.ACCENT),
                on_click=lambda e, sid=s["id"], gf=grade_f, nf=note_f: self._save_entry(
                    ev["id"], sid, gf, nf
                ),
            )
            self._grade_panel.controls.append(
                ft.Row(
                    controls=[
                        ft.Text(name, color=theme.TEXT, size=13, width=180),
                        grade_f,
                        note_f,
                        save_btn,
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            )

        self._page.update()

    def _save_entry(
        self,
        evaluation_id: int,
        student_id: int,
        grade_f: ft.TextField,
        note_f: ft.TextField,
    ) -> None:
        grade: float | None = None
        if grade_f.value and grade_f.value.strip():
            try:
                grade = float(grade_f.value.strip())
            except ValueError:
                self._show_snack("Grade must be a number.", error=True)
                return
        note = note_f.value.strip() or None
        try:
            self._api.upsert_entry(evaluation_id, student_id, grade=grade, note=note)
            self._show_snack("Saved.")
        except httpx.HTTPStatusError as ex:
            self._show_snack(ex.response.json().get("detail", "Error saving."), error=True)

    def _close_grade_panel(self) -> None:
        self._grade_panel.visible = False
        self._selected_eval = None
        self._page.update()

    # ── Create dialog ─────────────────────────────────────────────────────────

    def _open_create_dialog(self, e: ft.ControlEvent) -> None:
        classes: list[dict] = []
        try:
            classes = self._api.get_classes()
        except Exception:
            pass
        if not classes:
            self._show_snack("No centers available. Create a center first.")
            return

        title_f = ft.TextField(label="Title", **theme.input_style())
        desc_f = ft.TextField(
            label="Description (optional)",
            **theme.input_style(),
            multiline=True,
            max_lines=3,
        )
        class_dd = ft.Dropdown(
            label="Center",
            options=[ft.dropdown.Option(str(c["id"]), c["name"]) for c in classes],
            bgcolor=theme.SURFACE,
            color=theme.TEXT,
        )
        err = ft.Text("", color=theme.ERROR, size=12)

        def submit(e: ft.ControlEvent) -> None:
            if not title_f.value or not class_dd.value:
                err.value = "Title and class are required."
                self._page.update()
                return
            try:
                self._api.create_evaluation(
                    title_f.value.strip(),
                    int(class_dd.value),
                    desc_f.value.strip() or None,
                )
                dlg.open = False
                self._load()
            except httpx.HTTPStatusError as ex:
                err.value = ex.response.json().get("detail", "Error.")
            self._page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("New Evaluation", color=theme.TEXT),
            bgcolor=theme.SURFACE,
            content=ft.Column([title_f, desc_f, class_dd, err], tight=True),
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
                    width=280,
                    controls=[
                        ft.Row(
                            controls=[
                                ft.Text(
                                    "Evaluations",
                                    size=18,
                                    weight=ft.FontWeight.BOLD,
                                    color=theme.TEXT,
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.ADD,
                                    icon_color=theme.ACCENT,
                                    on_click=self._open_create_dialog,
                                ),
                            ]
                        ),
                        self._list_view,
                    ],
                ),
                ft.VerticalDivider(width=1, color=theme.BORDER),
                ft.Container(
                    content=self._grade_panel,
                    expand=True,
                    padding=ft.padding.only(left=20),
                ),
            ],
        )
