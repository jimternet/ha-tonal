"""Data coordinator for Tonal."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import TonalApiError, TonalAuthError, TonalClient
from .const import CONF_REFRESH_TOKEN, DEFAULT_SCAN_INTERVAL, DOMAIN, HEAVY_REFRESH_MAX_AGE, RECENT_WORKOUTS

_LOGGER = logging.getLogger(__name__)


@dataclass
class TonalData:
    user: dict[str, Any]
    profile: dict[str, Any]
    last_workout: dict[str, Any] | None
    workouts_this_week: int
    volume_this_week: int
    strength: dict[str, float] = field(default_factory=dict)   # region -> score
    families: dict[str, float] = field(default_factory=dict)   # muscle family -> score


def parse_time(value: str | None) -> datetime | None:
    return dt_util.parse_datetime(value) if value else None


class TonalCoordinator(DataUpdateCoordinator[TonalData]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: TonalClient) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, update_interval=DEFAULT_SCAN_INTERVAL)
        self.entry = entry
        self.client = client
        self.user_id: str | None = None
        self._user: dict[str, Any] | None = None
        self._recent: list[dict[str, Any]] | None = None
        self._scores: list[dict[str, Any]] | None = None
        self._seen_total: int | None = None
        self._heavy_at: datetime | None = None

    async def _async_update_data(self) -> TonalData:
        try:
            # userinfo: once per HA start (only needed for the user id).
            if self._user is None:
                self._user = await self.client.userinfo()
                self.user_id = self._user["id"]
            # profile: one light call per poll; totalWorkouts tells us if anything new happened.
            profile = await self.client.profile(self.user_id)
            total = profile.get("totalWorkouts")
            now_ = dt_util.utcnow()
            stale = self._heavy_at is None or now_ - self._heavy_at > HEAVY_REFRESH_MAX_AGE
            if self._recent is None or total != self._seen_total or stale:
                # Heavier calls only after a new workout (or every few hours as a safety net).
                self._recent = await self.client.recent_workouts(self.user_id, RECENT_WORKOUTS)
                self._scores = await self.client.strength_scores_current(self.user_id)
                self._seen_total, self._heavy_at = total, now_
            user, recent, scores = self._user, self._recent, self._scores
        except TonalAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except TonalApiError as err:
            raise UpdateFailed(str(err)) from err

        # Persist a rotated refresh token so restarts don't need the password.
        if self.client.refresh_token and self.client.refresh_token != self.entry.data.get(CONF_REFRESH_TOKEN):
            self.hass.config_entries.async_update_entry(
                self.entry, data={**self.entry.data, CONF_REFRESH_TOKEN: self.client.refresh_token}
            )

        # Week = Monday 00:00 local time.
        now = dt_util.now()
        week_start = dt_util.start_of_local_day(now) - timedelta(days=now.weekday())
        this_week = [
            w for w in recent
            if (t := parse_time(w.get("beginTime"))) and t >= week_start
        ]

        strength: dict[str, float] = {}
        families: dict[str, float] = {}
        for row in scores or []:
            region = (row.get("strengthBodyRegion") or "").lower().replace(" ", "_")
            if region:
                strength[region] = row.get("score")
            for fam in row.get("familyActivity") or []:
                if fam.get("strengthFamily"):
                    families[fam["strengthFamily"].lower()] = round(fam.get("score") or 0, 1)

        return TonalData(
            user=user,
            profile=profile,
            last_workout=recent[0] if recent else None,
            workouts_this_week=len(this_week),
            volume_this_week=sum(int(w.get("totalVolume") or 0) for w in this_week),
            strength=strength,
            families=families,
        )
