#!/usr/bin/env python3
"""
Authors: Ran# <ran.hash@proton.me>
Created: 2026/04/09 14:11:12.473979
Revised: 2026/04/20
"""

from dataclasses import dataclass, field
from typing import Any

import httpx


@dataclass
class APIClient:
    base_url: str = "http://localhost:8000/api/v1"
    _access_token: str | None = field(default=None, repr=False)
    _refresh_token: str | None = field(default=None, repr=False)
    role: str | None = field(default=None, repr=False)
    _client: httpx.Client = field(default_factory=httpx.Client, repr=False)

    def _headers(self) -> dict:
        h: dict[str, str] = {}
        if self._access_token:
            h["Authorization"] = f"Bearer {self._access_token}"
        return h

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        r = self._client.request(
            method, f"{self.base_url}{path}", headers=self._headers(), **kwargs
        )
        if r.status_code == 401 and self._refresh_token:
            self._do_refresh()
            r = self._client.request(
                method, f"{self.base_url}{path}", headers=self._headers(), **kwargs
            )
        r.raise_for_status()
        return r.json() if r.content else None

    def _do_refresh(self) -> None:
        try:
            r = self._client.post(
                f"{self.base_url}/auth/refresh",
                json={"refresh_token": self._refresh_token},
            )
            r.raise_for_status()
            data = r.json()
            self._access_token = data["access_token"]
            self._refresh_token = data["refresh_token"]
            self.role = data.get("role", self.role)
        except Exception:
            self._access_token = None
            self._refresh_token = None

    # ── Auth ────────────────────────────────────────────────────────────────

    def login(self, username: str, password: str) -> dict:
        r = self._client.post(
            f"{self.base_url}/auth/login",
            data={"username": username, "password": password},
        )
        r.raise_for_status()
        data = r.json()
        self._access_token = data["access_token"]
        self._refresh_token = data["refresh_token"]
        self.role = data.get("role")
        return data

    def refresh(self) -> None:
        self._do_refresh()

    def change_password(self, current_password: str, new_password: str) -> None:
        self._request(
            "POST",
            "/auth/change-password",
            json={"current_password": current_password, "new_password": new_password},
        )

    def logout(self) -> None:
        try:
            self._request(
                "POST", "/auth/logout", json={"refresh_token": self._refresh_token}
            )
        finally:
            self._access_token = None
            self._refresh_token = None
            self.role = None

    @property
    def is_authenticated(self) -> bool:
        return self._access_token is not None

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    # ── Admin / Users ────────────────────────────────────────────────────────

    def get_users(self, limit: int = 500, offset: int = 0) -> list[dict]:
        return self._request("GET", "/admin/users", params={"limit": limit, "offset": offset})

    def create_user(
        self,
        username: str,
        email: str,
        password: str,
        role: str = "teacher",
        is_approved: bool = False,
    ) -> dict:
        return self._request(
            "POST",
            "/admin/users",
            json={
                "username": username,
                "email": email,
                "password": password,
                "role": role,
                "is_approved": is_approved,
            },
        )

    def approve_user(self, user_id: int) -> dict:
        return self._request("PATCH", f"/admin/users/{user_id}/approve")

    def deactivate_user(self, user_id: int) -> dict:
        return self._request("PATCH", f"/admin/users/{user_id}/deactivate")

    def reset_user_password(self, user_id: int, new_password: str) -> None:
        self._request(
            "PATCH",
            f"/admin/users/{user_id}/reset-password",
            json={"new_password": new_password},
        )

    # ── Students ─────────────────────────────────────────────────────────────

    def get_students(self, limit: int = 500, offset: int = 0) -> list[dict]:
        return self._request("GET", "/students/", params={"limit": limit, "offset": offset})

    def create_student(
        self, first_name: str, last_name: str, student_code: str | None = None
    ) -> dict:
        return self._request(
            "POST",
            "/students/",
            json={"first_name": first_name, "last_name": last_name, "student_code": student_code},
        )

    def update_student(self, student_id: int, **fields: Any) -> dict:
        return self._request("PATCH", f"/students/{student_id}", json=fields)

    def archive_student(self, student_id: int) -> None:
        self._request("DELETE", f"/students/{student_id}/archive")

    # ── Classes ───────────────────────────────────────────────────────────────

    def get_classes(self, limit: int = 500, offset: int = 0) -> list[dict]:
        return self._request("GET", "/classes/", params={"limit": limit, "offset": offset})

    def create_class(
        self, name: str, year: str, teacher_id: int | None = None
    ) -> dict:
        return self._request(
            "POST",
            "/classes/",
            json={"name": name, "year": year, "teacher_id": teacher_id},
        )

    def get_class_students(self, class_id: int, limit: int = 500, offset: int = 0) -> list[dict]:
        return self._request(
            "GET", f"/classes/{class_id}/students", params={"limit": limit, "offset": offset}
        )

    def add_student_to_class(self, class_id: int, student_id: int) -> None:
        self._request(
            "POST", f"/classes/{class_id}/students", json={"student_id": student_id}
        )

    def remove_student_from_class(self, class_id: int, student_id: int) -> None:
        self._request("DELETE", f"/classes/{class_id}/students/{student_id}")

    # ── Evaluations ───────────────────────────────────────────────────────────

    def get_evaluation_entries(
        self, evaluation_id: int, limit: int = 500, offset: int = 0
    ) -> list[dict]:
        return self._request(
            "GET",
            f"/evaluations/{evaluation_id}/entries",
            params={"limit": limit, "offset": offset},
        )

    def get_evaluations(
        self, class_id: int | None = None, limit: int = 500, offset: int = 0
    ) -> list[dict]:
        params: dict = {"limit": limit, "offset": offset}
        if class_id is not None:
            params["class_id"] = class_id
        return self._request("GET", "/evaluations/", params=params)

    def create_evaluation(
        self, title: str, class_id: int, description: str | None = None
    ) -> dict:
        return self._request(
            "POST",
            "/evaluations/",
            json={"title": title, "class_id": class_id, "description": description},
        )

    def upsert_entry(
        self,
        evaluation_id: int,
        student_id: int,
        grade: float | None = None,
        note: str | None = None,
    ) -> dict:
        return self._request(
            "PUT",
            f"/evaluations/{evaluation_id}/entries/{student_id}",
            json={"grade": grade, "note": note},
        )

    # ── Audit ─────────────────────────────────────────────────────────────────

    def get_audit_logs(
        self,
        actor_id: int | None = None,
        action: str | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[dict]:
        params = {
            k: v
            for k, v in {
                "actor_id": actor_id,
                "action": action,
                "limit": limit,
                "offset": offset,
            }.items()
            if v is not None
        }
        return self._request("GET", "/audit/", params=params)
