"""Config flow for Tonal."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import TonalApiError, TonalAuthError, TonalClient
from .const import CONF_REFRESH_TOKEN, CONF_USER_ID, DOMAIN

SCHEMA = vol.Schema({vol.Required(CONF_EMAIL): str, vol.Required(CONF_PASSWORD): str})


class TonalConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _validate(self, email: str, password: str) -> tuple[dict, str | None]:
        client = TonalClient(async_get_clientsession(self.hass), email, password)
        await client.login()
        user = await client.userinfo()
        return user, client.refresh_token

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                user, refresh = await self._validate(user_input[CONF_EMAIL], user_input[CONF_PASSWORD])
            except TonalAuthError:
                errors["base"] = "invalid_auth"
            except TonalApiError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(user["id"])
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user.get("username") or user_input[CONF_EMAIL],
                    data={**user_input, CONF_REFRESH_TOKEN: refresh, CONF_USER_ID: user["id"]},
                )
        return self.async_show_form(step_id="user", data_schema=SCHEMA, errors=errors)

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            try:
                _, refresh = await self._validate(entry.data[CONF_EMAIL], user_input[CONF_PASSWORD])
            except TonalAuthError:
                errors["base"] = "invalid_auth"
            except TonalApiError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD], CONF_REFRESH_TOKEN: refresh}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): str}),
            errors=errors,
        )
