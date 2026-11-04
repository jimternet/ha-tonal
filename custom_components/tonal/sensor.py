"""Sensors for Tonal."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfMass, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TonalCoordinator, TonalData, parse_time

STRENGTH_FAMILIES = [
    "back", "biceps", "chest", "shoulders", "triceps",
    "abs", "obliques", "glutes", "hamstrings", "quads",
]


def _lw(key: str) -> Callable[[TonalData], Any]:
    return lambda d: (d.last_workout or {}).get(key)


def _streak(key: str) -> Callable[[TonalData], Any]:
    return lambda d: (d.profile.get("currentStreak") or {}).get(key)


@dataclass(frozen=True, kw_only=True)
class TonalSensorDescription(SensorEntityDescription):
    value_fn: Callable[[TonalData], Any]
    attrs_fn: Callable[[TonalData], dict[str, Any]] | None = None


def _last_workout_attrs(d: TonalData) -> dict[str, Any]:
    w = d.last_workout or {}
    keys = ("id", "workoutType", "programId", "beginTime", "endTime", "totalSets",
            "totalMovements", "percentCompleted", "completed", "deviceId", "mcbServiceVersion")
    return {k: w.get(k) for k in keys if k in w}


SENSORS: tuple[TonalSensorDescription, ...] = (
    TonalSensorDescription(key="last_workout", translation_key="last_workout", icon="mdi:dumbbell",
                           value_fn=_lw("workoutTitle"), attrs_fn=_last_workout_attrs),
    TonalSensorDescription(key="last_workout_time", translation_key="last_workout_time",
                           device_class=SensorDeviceClass.TIMESTAMP,
                           value_fn=lambda d: parse_time((d.last_workout or {}).get("beginTime"))),
    TonalSensorDescription(key="last_workout_volume", translation_key="last_workout_volume",
                           device_class=SensorDeviceClass.WEIGHT, native_unit_of_measurement=UnitOfMass.POUNDS,
                           value_fn=_lw("totalVolume")),
    TonalSensorDescription(key="last_workout_duration", translation_key="last_workout_duration",
                           device_class=SensorDeviceClass.DURATION, native_unit_of_measurement=UnitOfTime.SECONDS,
                           suggested_unit_of_measurement=UnitOfTime.MINUTES, value_fn=_lw("totalDuration")),
    TonalSensorDescription(key="last_workout_reps", translation_key="last_workout_reps", icon="mdi:repeat",
                           value_fn=_lw("totalReps")),
    TonalSensorDescription(key="workouts_this_week", translation_key="workouts_this_week", icon="mdi:calendar-week",
                           state_class=SensorStateClass.MEASUREMENT, value_fn=lambda d: d.workouts_this_week),
    TonalSensorDescription(key="volume_this_week", translation_key="volume_this_week",
                           device_class=SensorDeviceClass.WEIGHT, native_unit_of_measurement=UnitOfMass.POUNDS,
                           state_class=SensorStateClass.MEASUREMENT, value_fn=lambda d: d.volume_this_week),
    TonalSensorDescription(key="total_workouts", translation_key="total_workouts", icon="mdi:counter",
                           state_class=SensorStateClass.TOTAL_INCREASING, value_fn=lambda d: d.profile.get("totalWorkouts")),
    TonalSensorDescription(key="total_volume", translation_key="total_volume",
                           device_class=SensorDeviceClass.WEIGHT, native_unit_of_measurement=UnitOfMass.POUNDS,
                           state_class=SensorStateClass.TOTAL_INCREASING, value_fn=lambda d: d.profile.get("totalVolume")),
    TonalSensorDescription(key="current_streak", translation_key="current_streak", icon="mdi:fire",
                           native_unit_of_measurement="weeks", value_fn=_streak("currentStreak")),
    TonalSensorDescription(key="max_streak", translation_key="max_streak", icon="mdi:trophy",
                           native_unit_of_measurement="weeks", value_fn=_streak("maxStreak")),
    *(
        TonalSensorDescription(key=f"strength_{r}", translation_key=f"strength_{r}", icon="mdi:arm-flex",
                               state_class=SensorStateClass.MEASUREMENT,
                               value_fn=(lambda r: lambda d: d.strength.get(r))(r))
        for r in ("overall", "upper_body", "lower_body", "core")
    ),
    *(
        TonalSensorDescription(key=f"strength_family_{f}", translation_key=f"strength_family_{f}",
                               icon="mdi:arm-flex-outline", state_class=SensorStateClass.MEASUREMENT,
                               entity_registry_enabled_default=False,
                               value_fn=(lambda f: lambda d: d.families.get(f))(f))
        for f in STRENGTH_FAMILIES
    ),
)


async def async_setup_entry(hass: HomeAssistant, entry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: TonalCoordinator = entry.runtime_data
    async_add_entities(TonalSensor(coordinator, desc) for desc in SENSORS)


class TonalSensor(CoordinatorEntity[TonalCoordinator], SensorEntity):
    _attr_has_entity_name = True
    entity_description: TonalSensorDescription

    def __init__(self, coordinator: TonalCoordinator, description: TonalSensorDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        uid = coordinator.entry.unique_id
        self._attr_unique_id = f"{uid}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, uid)},
            name=f"Tonal ({coordinator.entry.title})",
            manufacturer="Tonal",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.attrs_fn
        return fn(self.coordinator.data) if fn else None
