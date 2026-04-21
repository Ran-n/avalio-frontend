#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:12.642041
Revised: 2026/04/20
"""

import flet as ft

from app import theme


def _initials(name: str) -> str:
    parts = name.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[-1][0]).upper()
    return name[:2].upper() if name else "?"


class PreviewPanel:
    def __init__(self) -> None:
        self._avatar = ft.CircleAvatar(
            content=ft.Text("?", size=22, weight=ft.FontWeight.BOLD, color=theme.BG),
            bgcolor=theme.ACCENT,
            radius=36,
        )
        self._title = ft.Text("", size=15, weight=ft.FontWeight.BOLD, color=theme.TEXT, text_align=ft.TextAlign.CENTER)
        self._subtitle = ft.Text("", size=11, color=theme.TEXT_DIM, text_align=ft.TextAlign.CENTER, visible=False)
        self._rows_col = ft.Column(spacing=6)
        self._actions_row = ft.Row(spacing=4, visible=False, wrap=True)
        self._container = ft.Container(
            visible=False,
            width=240,
            bgcolor=theme.SURFACE,
            border_radius=10,
            padding=20,
            border=ft.border.all(1, theme.BORDER),
            content=ft.Column(
                [
                    ft.Column(
                        [self._avatar, self._title, self._subtitle],
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                        spacing=6,
                    ),
                    ft.Divider(height=12, color=theme.BORDER),
                    self._rows_col,
                    self._actions_row,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=8,
            ),
        )

    def show(
        self,
        title: str,
        rows: list[tuple[str, str]],
        actions: list[ft.Control] | None = None,
        subtitle: str | None = None,
    ) -> None:
        self._avatar.content = ft.Text(
            _initials(title), size=22, weight=ft.FontWeight.BOLD, color=theme.BG
        )
        self._title.value = title
        if subtitle:
            self._subtitle.value = subtitle
            self._subtitle.visible = True
        else:
            self._subtitle.visible = False
        self._rows_col.controls.clear()
        for label, value in rows:
            self._rows_col.controls.append(
                ft.Row(
                    [
                        ft.Text(f"{label}:", color=theme.TEXT_DIM, size=12, width=80),
                        ft.Text(value, color=theme.TEXT, size=13),
                    ]
                )
            )
        if actions:
            self._actions_row.controls.clear()
            self._actions_row.controls.extend(actions)
            self._actions_row.visible = True
        else:
            self._actions_row.visible = False
        self._container.visible = True

    def hide(self) -> None:
        self._container.visible = False

    def build(self) -> ft.Control:
        return self._container
