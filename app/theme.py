#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:12.924345
Revised: 2026/04/09 14:11:12.924345
"""

import flet as ft

BG = "#0d0d0d"
SURFACE = "#1a1a1a"
BORDER = "#2a2a2a"
ACCENT = "#c0ff70"
TEXT = "#f0f0f0"
TEXT_DIM = "#888888"
ERROR = "#ff4d4d"
WARNING = "#ffaa00"
SUCCESS = "#4dff91"


def input_style() -> dict:
    return {
        "bgcolor": SURFACE,
        "border_color": BORDER,
        "focused_border_color": ACCENT,
        "color": TEXT,
        "cursor_color": ACCENT,
        "label_style": ft.TextStyle(color=TEXT_DIM),
    }
