#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:14.160168
Revised: 2026/04/09 14:11:14.160168
"""

import flet as ft

from app import theme
from app.client.api import APIClient
from app.views.dashboard import DashboardView
from app.views.login import LoginView


def main(page: ft.Page) -> None:
    page.title = "Avaliario"
    page.bgcolor = theme.BG
    page.padding = 0
    page.theme_mode = ft.ThemeMode.DARK
    page.window.min_width = 900
    page.window.min_height = 600
    page.window.icon = "icon.png"

    api = APIClient()
    current_route: list[str] = ["login"]

    def route_to(view_name: str) -> None:
        current_route[0] = view_name
        page.clean()
        if view_name == "login":
            page.add(LoginView(page, api, on_login=lambda: route_to("dashboard")).build())
            page.update()
        elif view_name == "dashboard":
            dashboard = DashboardView(page, api, on_logout=lambda: route_to("login"))
            page.add(dashboard.build())
            page.update()
            dashboard._show("students")

    def on_keyboard(e: ft.KeyboardEvent) -> None:
        if e.key == "Escape":
            if current_route[0] == "login":
                page.window.close()
            else:
                route_to("login")

    page.on_keyboard_event = on_keyboard

    route_to("login")


ft.run(main)
