#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:13.492640
Revised: 2026/04/20
"""

import threading
from typing import Callable

import flet as ft

from app import theme
from app.client.api import APIClient
from app.components.sidebar import Sidebar
from app.views.admin.accounts import AccountsView
from app.views.admin.audit_log import AuditLogView
from app.views.centers import CentersView
from app.views.evaluations import EvaluationsView
from app.views.students import StudentsView
from app.views.teachers import TeachersView


class DashboardView:
    def __init__(
        self, page: ft.Page, api: APIClient, on_logout: Callable[[], None]
    ) -> None:
        self._page = page
        self._api = api
        self._on_logout = on_logout
        self._content_area = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO)

    def _show(self, view_name: str) -> None:
        self._content_area.controls.clear()
        views: dict[str, type] = {
            "students": StudentsView,
            "teachers": TeachersView,
            "centers": CentersView,
            "evaluations": EvaluationsView,
            "accounts": AccountsView,
            "audit": AuditLogView,
        }
        cls = views.get(view_name)
        if cls:
            view = cls(self._page, self._api)
            self._content_area.controls.append(view.build())
            self._page.update()
            threading.Thread(target=view._load, daemon=True).start()

    def build(self) -> ft.Control:
        sidebar = Sidebar(
            on_navigate=self._show,
            on_logout=self._on_logout,
            page=self._page,
            api=self._api,
            is_admin=self._api.is_admin,
        )
        return ft.Row(
            expand=True,
            spacing=0,
            controls=[
                sidebar.build(),
                ft.VerticalDivider(width=1, color=theme.BORDER),
                ft.Container(
                    content=self._content_area,
                    expand=True,
                    padding=20,
                    bgcolor=theme.BG,
                ),
            ],
        )
