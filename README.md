# avalio-frontend

Flet desktop client for **Avaliario**. Communicates with `avalio-backend` over HTTP via `httpx`. Renders using Flutter under the hood.

## Stack

| Layer | Tech |
|---|---|
| UI framework | Flet (Python + Flutter renderer) |
| HTTP client | httpx (sync) |
| Package manager | uv |

## Project structure

```
avalio-frontend/
├── main.py                         # Entry point, routing (login ↔ dashboard)
└── app/
    ├── theme.py                    # Color constants and input_style() helper
    ├── client/
    │   └── api.py                  # APIClient dataclass — all HTTP calls, auto token refresh
    ├── components/
    │   ├── sidebar.py              # Nav sidebar; admin section hidden for teacher role
    │   └── preview_panel.py        # Right-side detail panel (show/hide, optional actions)
    └── views/
        ├── login.py                # Login form
        ├── dashboard.py            # Shell: sidebar + content area
        ├── students.py             # Student list + preview + edit/archive/create
        ├── classes.py              # Class list + create + student enrollment panel
        ├── evaluations.py          # Evaluation list + per-student grade entry panel
        └── admin/
            ├── accounts.py         # User management table (admin only)
            └── audit_log.py        # Audit log table with filter (admin only)
```

## Setup

```bash
uv sync
uv run python main.py
```

The app connects to `http://localhost:8000` by default. Make sure `avalio-backend` is running first.

## Architecture

### Routing

`main.py` manages top-level navigation with a `route_to(view_name)` function. It calls `page.clean()` then `page.add()` to swap between the login screen and the dashboard. There are no Flet routes or URL navigation — it's a simple two-state desktop app.

### API client

`APIClient` is a plain dataclass in `app/client/api.py`. It holds the `base_url`, `_access_token`, `_refresh_token`, and `role` in memory (never written to disk). All requests go through `_request()`, which sets the `Authorization: Bearer` header automatically.

Token refresh is automatic: `_request()` intercepts 401 responses, calls `_do_refresh()` to obtain a new token pair, then retries the original request transparently.

### Views

Each view is a class with:
- `__init__(page, api)` — stores references, initializes controls
- `_load()` — calls the API and populates state
- `_render()` / `_render_*()` — rebuilds controls from state
- `build()` — calls `_load()` and returns the root Flet control

### Theme

All colors and the `input_style()` helper live in `app/theme.py`. Dark mode only. No light theme exists.

| Token | Value | Use |
|---|---|---|
| `BG` | `#0d0d0d` | Page background |
| `SURFACE` | `#1a1a1a` | Cards, dialogs, tables |
| `BORDER` | `#2a2a2a` | Dividers, table borders |
| `ACCENT` | `#c0ff70` | Buttons, focus rings |
| `TEXT` | `#f0f0f0` | Primary text |
| `TEXT_DIM` | `#888888` | Subtitles, labels |
| `ERROR` | `#ff4d4d` | Errors, deactivate actions |
| `WARNING` | `#ffaa00` | Pending/unapproved state |
| `SUCCESS` | `#4dff91` | Active/approved state |

---

## What's done

- [x] Login view with error display
- [x] Dashboard shell with sidebar navigation
- [x] Sidebar with nav buttons (Students, Classes, Evaluations, Accounts, Audit Log), Change Password, and logout
- [x] Role-based sidebar — Accounts and Audit Log hidden for teacher role
- [x] Token auto-refresh — 401 responses trigger a transparent token refresh and retry
- [x] Students view: list, click-to-preview, create/edit/archive dialogs, loading spinner, empty state
- [x] Classes view: list, create dialog, enrollment panel showing Enroll/Remove per student (live state)
- [x] Evaluations view: list, create dialog, per-student grade + note entry with save
- [x] Accounts view (admin): DataTable with approve/deactivate/reset-password actions, create dialog, loading spinner
- [x] Audit log view (admin): DataTable with action filter and refresh, loading spinner, empty state
- [x] PreviewPanel component: right-side detail display with optional action buttons
- [x] Change password dialog (sidebar, all users)
- [x] Reset password dialog (accounts view, admin only)
- [x] Pagination support in all APIClient methods (limit/offset params)
- [x] Error toasts on all API failures
- [x] Full APIClient covering all backend endpoints

## What's left to do

- [ ] **Session persistence** — tokens are in memory only; closing and reopening the app requires logging in again (acceptable for now)
- [ ] **Window icon and title** — uses Flet defaults; no custom branding applied
