"""The Tonal integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TonalClient
from .const import CONF_REFRESH_TOKEN
from .coordinator import TonalCoordinator

PLATFORMS = [Platform.SENSOR]

type TonalConfigEntry = ConfigEntry[TonalCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: TonalConfigEntry) -> bool:
    client = TonalClient(
        async_get_clientsession(hass),
        entry.data[CONF_EMAIL],
        entry.data.get(CONF_PASSWORD),
        entry.data.get(CONF_REFRESH_TOKEN),
    )
    coordinator = TonalCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TonalConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
