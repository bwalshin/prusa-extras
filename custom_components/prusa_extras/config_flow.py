"""UI setup, options and credential recovery for Prusa Extras."""

import asyncio
from functools import partial

import probatio
from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import callback
from httpx import AsyncClient, HTTPError
from pyprusalink import PrusaLink
from pyprusalink.types import InvalidAuth, PrusaLinkError

from .const import (
    CONF_ACTIVE_INTERVAL,
    CONF_ADAPTIVE,
    CONF_CURRENCY,
    CONF_DEMO,
    CONF_DEMO_STATE,
    CONF_IDLE_INTERVAL,
    CONF_INTERVAL,
    DEFAULT_ACTIVE_INTERVAL,
    DEFAULT_IDLE_INTERVAL,
    DEFAULT_INTERVAL,
    DEMO_STATES,
    DEMO_UNIQUE_ID,
    DOMAIN,
)
from .data import mapping, normalize_host
from .file_browser import FileBrowserFlow


def user_schema(defaults=None):
    defaults = defaults or {}
    return probatio.Schema(
        {
            probatio.Required("host", default=defaults.get("host", "")): str,
            probatio.Required("username", default=defaults.get("username", "maker")): str,
            probatio.Required(probatio.Secret("password")): str,
        }
    )


async def validate(hass, data):
    client = await hass.async_add_executor_job(partial(AsyncClient, timeout=10, trust_env=False))
    async with client:
        api = PrusaLink(client, data["host"], data["username"], data["password"])
        async with asyncio.timeout(15):
            info = mapping(await api.get_info())
            version = mapping(await api.get_version())
            status = await api.get_status()
            job = await api.get_job()
    if not isinstance(status, dict) or not isinstance(status.get("printer"), dict):
        raise TypeError("Invalid status response")
    if job is not None and not isinstance(job, dict):
        raise TypeError("Invalid job response")
    return info, version


class PrusaExtrasConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return PrusaExtrasOptionsFlow()

    async def async_step_user(self, user_input=None):
        # Preserve direct form submissions from a setup already in progress.
        if user_input is not None:
            return await self.async_step_printer(user_input)
        return self.async_show_menu(
            step_id="user",
            menu_options={"printer": "Connect a printer", "demo": "Demo printer (sample data)"},
        )

    async def async_step_demo(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(DEMO_UNIQUE_ID)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="Prusa Extras Demo", data={CONF_DEMO: True})
        return self.async_show_form(step_id="demo", data_schema=probatio.Schema({}))

    async def async_step_printer(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                data = dict(user_input)
                data["host"] = normalize_host(data["host"])
            except ValueError:
                errors["host"] = "invalid_host"
            else:
                try:
                    info, version = await validate(self.hass, data)
                except InvalidAuth:
                    errors["base"] = "invalid_auth"
                except PrusaLinkError, HTTPError, TimeoutError, OSError, ValueError, TypeError:
                    errors["base"] = "cannot_connect"
                else:
                    await self.async_set_unique_id(str(info.get("serial") or data["host"]))
                    self._abort_if_unique_id_configured()
                    title = info.get("name") or version.get("hostname") or "Prusa"
                    return self.async_create_entry(title=f"{title} Extras", data=data)
        return self.async_show_form(step_id="printer", data_schema=user_schema(user_input), errors=errors)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        entry = self._get_reauth_entry()
        errors = {}
        if user_input is not None:
            data = dict(entry.data)
            data.update(user_input)
            try:
                info, _ = await validate(self.hass, data)
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except PrusaLinkError, HTTPError, TimeoutError, OSError, ValueError, TypeError:
                errors["base"] = "cannot_connect"
            else:
                if info.get("serial") and entry.unique_id != str(info["serial"]):
                    return self.async_abort(reason="wrong_printer")
                return self.async_update_reload_and_abort(entry, data_updates=data)
        schema = probatio.Schema(
            {
                probatio.Required("username", default=entry.data["username"]): str,
                probatio.Required(probatio.Secret("password")): str,
            }
        )
        return self.async_show_form(step_id="reauth_confirm", data_schema=schema, errors=errors)


class PrusaExtrasOptionsFlow(FileBrowserFlow, OptionsFlow):
    async def async_step_init(self, user_input=None):
        # Accept submissions from an options form opened before an upgrade.
        if user_input is not None:
            if CONF_DEMO_STATE in user_input:
                return await self.async_step_demo(user_input)
            return await self.async_step_settings(user_input)
        choices = {"settings": "Polling and currency settings", "files": "Browse file metadata"}
        if self.config_entry.data.get(CONF_DEMO):
            choices = {"demo": "Simulated state", **choices}
        return self.async_show_menu(step_id="init", menu_options=choices)

    async def async_step_demo(self, user_input=None):
        if user_input is not None:
            state = user_input[CONF_DEMO_STATE]
            if state in DEMO_STATES:
                return self.async_create_entry(
                    title="", data={**self.config_entry.options, CONF_DEMO_STATE: state}
                )
        return self.async_show_form(
            step_id="demo",
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_DEMO_STATE, default=self.config_entry.options.get(CONF_DEMO_STATE, "PRINTING")
                    ): probatio.In(DEMO_STATES),
                }
            ),
        )

    async def async_step_settings(self, user_input=None):
        errors = {}
        if user_input is not None:
            options = dict(self.config_entry.options)
            options.update(user_input)
            interval = options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
            active = options.get(CONF_ACTIVE_INTERVAL, DEFAULT_ACTIVE_INTERVAL)
            idle = options.get(CONF_IDLE_INTERVAL, DEFAULT_IDLE_INTERVAL)
            currency = options.get(CONF_CURRENCY, "").strip().upper()
            if isinstance(interval, bool) or not 10 <= interval <= 300:
                errors[CONF_INTERVAL] = "invalid_interval"
            if isinstance(active, bool) or not 5 <= active <= 60:
                errors[CONF_ACTIVE_INTERVAL] = "invalid_active"
            if isinstance(idle, bool) or not 15 <= idle <= 300 or active > idle:
                errors[CONF_IDLE_INTERVAL] = "invalid_idle"
            if currency and (len(currency) != 3 or not currency.isascii() or not currency.isalpha()):
                errors[CONF_CURRENCY] = "invalid_currency"
            if not errors:
                options.update(
                    {
                        CONF_INTERVAL: interval,
                        CONF_ACTIVE_INTERVAL: active,
                        CONF_IDLE_INTERVAL: idle,
                        CONF_ADAPTIVE: options.get(CONF_ADAPTIVE, True),
                        CONF_CURRENCY: currency,
                    }
                )
                return self.async_create_entry(title="", data=options)
        defaults = dict(self.config_entry.options)
        defaults.update(user_input or {})
        schema = probatio.Schema(
            {
                probatio.Required(CONF_ADAPTIVE, default=defaults.get(CONF_ADAPTIVE, True)): bool,
                probatio.Required(
                    CONF_ACTIVE_INTERVAL, default=defaults.get(CONF_ACTIVE_INTERVAL, DEFAULT_ACTIVE_INTERVAL)
                ): int,
                probatio.Required(
                    CONF_IDLE_INTERVAL, default=defaults.get(CONF_IDLE_INTERVAL, DEFAULT_IDLE_INTERVAL)
                ): int,
                probatio.Required(CONF_INTERVAL, default=defaults.get(CONF_INTERVAL, DEFAULT_INTERVAL)): int,
                probatio.Optional(CONF_CURRENCY, default=defaults.get(CONF_CURRENCY, "")): str,
            }
        )
        return self.async_show_form(step_id="settings", data_schema=schema, errors=errors)
