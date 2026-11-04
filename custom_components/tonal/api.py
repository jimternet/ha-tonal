"""Minimal async client for Tonal's cloud API (reverse engineered from app 8.40.0)."""
from __future__ import annotations

import asyncio
import time
from typing import Any

import aiohttp

from .const import API_BASE, AUTH0_DOMAIN, CLIENT_ID, SCOPE


class TonalAuthError(Exception):
    """Credentials or refresh token rejected."""


class TonalApiError(Exception):
    """Non-auth API failure."""


class TonalClient:
    """Auth0 password/refresh grant + Bearer id_token against api.tonal.com/v6."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        email: str,
        password: str | None = None,
        refresh_token: str | None = None,
    ) -> None:
        self._session = session
        self._email = email
        self._password = password
        self.refresh_token = refresh_token
        self._id_token: str | None = None
        self._expires_at = 0.0
        self._lock = asyncio.Lock()

    async def _token_request(self, body: dict[str, Any]) -> None:
        url = f"https://{AUTH0_DOMAIN}/oauth/token"
        try:
            async with self._session.post(
                url, json={"client_id": CLIENT_ID, **body}, timeout=aiohttp.ClientTimeout(total=30)
            ) as resp:
                if resp.status in (400, 401, 403):
                    raise TonalAuthError(f"Auth0 rejected request ({resp.status}): {await resp.text()}")
                if resp.status != 200:
                    raise TonalApiError(f"Auth0 error {resp.status}")
                data = await resp.json()
        except aiohttp.ClientError as err:
            raise TonalApiError(f"Cannot reach Auth0: {err}") from err
        self._id_token = data["id_token"]
        self._expires_at = time.time() + int(data.get("expires_in", 3600)) - 120
        if data.get("refresh_token"):
            self.refresh_token = data["refresh_token"]

    async def login(self) -> None:
        if not self._password:
            raise TonalAuthError("No password available")
        await self._token_request(
            {"grant_type": "password", "username": self._email, "password": self._password, "scope": SCOPE}
        )

    async def _ensure_token(self) -> str:
        async with self._lock:
            if self._id_token and time.time() < self._expires_at:
                return self._id_token
            if self.refresh_token:
                try:
                    await self._token_request(
                        {"grant_type": "refresh_token", "refresh_token": self.refresh_token}
                    )
                    return self._id_token  # type: ignore[return-value]
                except TonalAuthError:
                    self.refresh_token = None
            await self.login()
            return self._id_token  # type: ignore[return-value]

    async def get(
        self, path: str, *, headers: dict[str, str] | None = None, params: dict | None = None, with_headers: bool = False
    ) -> Any:
        for attempt in (0, 1):
            token = await self._ensure_token()
            hdrs = {"Authorization": f"Bearer {token}", **(headers or {})}
            try:
                async with self._session.get(
                    f"{API_BASE}{path}", headers=hdrs, params=params, timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status == 401 and attempt == 0:
                        self._id_token = None  # force refresh, retry once
                        continue
                    if resp.status in (401, 403):
                        raise TonalAuthError(f"API rejected token ({resp.status})")
                    if resp.status >= 400:
                        raise TonalApiError(f"GET {path} -> {resp.status}")
                    body = await resp.json()
                    return (body, resp.headers) if with_headers else body
            except aiohttp.ClientError as err:
                raise TonalApiError(f"GET {path} failed: {err}") from err
        raise TonalAuthError("Unauthorized")

    # --- endpoints confirmed against live responses ---
    async def userinfo(self) -> dict:
        return await self.get("/users/userinfo")

    async def profile(self, user_id: str) -> dict:
        return await self.get(f"/users/{user_id}/profile")

    async def workout_activities(self, user_id: str, limit: int = 1, offset: int = 0) -> list[dict]:
        """Raw page. NOTE: the API orders workout-activities OLDEST first (verified live)."""
        return await self.get(
            f"/users/{user_id}/workout-activities",
            headers={"pg-offset": str(offset), "pg-limit": str(min(limit, 100))},
        )

    async def recent_workouts(self, user_id: str, count: int = 1) -> list[dict]:
        """Newest `count` workouts, newest first: read pg-total, then fetch the tail page."""
        count = min(count, 100)
        first, hdrs = await self.get(
            f"/users/{user_id}/workout-activities",
            headers={"pg-offset": "0", "pg-limit": "1"},
            with_headers=True,
        )
        total = int(hdrs.get("pg-total") or len(first))
        if total <= 1:
            return list(first)
        offset = max(total - count, 0)
        page = await self.workout_activities(user_id, limit=total - offset, offset=offset)
        return sorted(page, key=lambda w: w.get("beginTime") or "", reverse=True)

    async def strength_scores_current(self, user_id: str) -> list[dict]:
        return await self.get(f"/users/{user_id}/strength-scores/current")
