#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:13.237091
Revised: 2026/04/20
"""

import flet as ft

from app import theme
from app.client.api import APIClient


class AuditLogView:
    def __init__(self, page: ft.Page, api: APIClient) -> None:
        self._page = page
        self._api = api
        self._logs: list[dict] = []
        self._loading = ft.ProgressRing(width=20, height=20, color=theme.ACCENT, visible=False)
        self._empty = ft.Text("No log entries.", color=theme.TEXT_DIM, size=13, visible=False)
        self._action_filter = ft.TextField(
            label="Filter by action",
            **theme.input_style(),
            width=220,
            on_submit=lambda e: self._load(),
        )
        self._table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Timestamp", color=theme.TEXT_DIM)),
                ft.DataColumn(ft.Text("Actor", color=theme.TEXT_DIM)),
                ft.DataColumn(ft.Text("Action", color=theme.TEXT_DIM)),
                ft.DataColumn(ft.Text("Target", color=theme.TEXT_DIM)),
                ft.DataColumn(ft.Text("Detail", color=theme.TEXT_DIM)),
                ft.DataColumn(ft.Text("IP", color=theme.TEXT_DIM)),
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
            self._logs = self._api.get_audit_logs(
                action=self._action_filter.value.strip() or None,
                limit=200,
            )
        except Exception:
            self._logs = []
            self._show_snack("Could not load audit log.", error=True)
        finally:
            self._loading.visible = False
        self._render()

    def _render(self) -> None:
        self._table.rows.clear()
        self._empty.visible = not self._logs
        self._table.visible = bool(self._logs)
        for log in self._logs:
            target = (
                f"{log.get('target_type', '')} #{log.get('target_id', '')}"
                if log.get("target_type")
                else "—"
            )
            self._table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(
                            ft.Text(
                                log["timestamp"][:19].replace("T", " "),
                                color=theme.TEXT_DIM,
                                size=12,
                            )
                        ),
                        ft.DataCell(
                            ft.Text(
                                str(log.get("actor_id") or "system"),
                                color=theme.TEXT,
                                size=12,
                            )
                        ),
                        ft.DataCell(ft.Text(log["action"], color=theme.ACCENT, size=12)),
                        ft.DataCell(ft.Text(target, color=theme.TEXT, size=12)),
                        ft.DataCell(
                            ft.Text(
                                (log.get("detail") or "")[:60],
                                color=theme.TEXT_DIM,
                                size=11,
                            )
                        ),
                        ft.DataCell(
                            ft.Text(
                                log.get("ip_address") or "—",
                                color=theme.TEXT_DIM,
                                size=11,
                            )
                        ),
                    ]
                )
            )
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
                            "Audit Log",
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=theme.TEXT,
                        ),
                        self._action_filter,
                        ft.IconButton(
                            icon=ft.Icons.REFRESH,
                            icon_color=theme.ACCENT,
                            on_click=lambda e: self._load(),
                        ),
                        self._loading,
                    ]
                ),
                self._empty,
                self._table,
            ],
        )
