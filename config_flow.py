import logging

import requests
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    API_URL,
    CONF_API_KEY,
    CONF_FILTER_MODE,
    DEFAULT_FILTER_MODE,
    DOMAIN,
    FILTER_MODES,
)
from .coordinator import rate_limit_active, start_rate_limit_cooldown

_LOGGER = logging.getLogger(__name__)

# Stored values stay "active" / "recent"; the labels come from translations.
FILTER_MODE_SELECTOR = SelectSelector(
    SelectSelectorConfig(
        options=FILTER_MODES,
        mode=SelectSelectorMode.LIST,
        translation_key=CONF_FILTER_MODE,
    )
)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_KEY): str,
        vol.Optional(
            CONF_FILTER_MODE, default=DEFAULT_FILTER_MODE
        ): FILTER_MODE_SELECTOR,
    }
)


def _reconfigure_schema(filter_mode: str) -> vol.Schema:
    """Form for an existing entry. The stored key is never sent to the browser."""
    return vol.Schema(
        {
            vol.Optional(CONF_API_KEY): TextSelector(
                TextSelectorConfig(
                    type=TextSelectorType.PASSWORD, autocomplete="off"
                )
            ),
            vol.Required(CONF_FILTER_MODE, default=filter_mode): FILTER_MODE_SELECTOR,
        }
    )


def _check_api_key(api_key: str) -> str | None:
    """Ask Parcel whether it accepts the key. Returns an error key, or None if OK.

    Blocking; run it in the executor. Costs one of the 20 requests per hour.
    """
    try:
        response = requests.get(
            API_URL,
            headers={"api-key": api_key},
            params={"filter_mode": "active"},
            timeout=10,
        )
    except requests.exceptions.RequestException as err:
        _LOGGER.warning("Could not reach the Parcel API to check the key: %s", err)
        return "cannot_connect"

    if response.status_code == 429:
        _LOGGER.warning(
            "Parcel API rate limited (429) while checking the key; "
            "pausing requests until %s",
            start_rate_limit_cooldown(),
        )
        return "rate_limited"

    if response.status_code in (401, 403):
        return "invalid_auth"

    if response.status_code >= 500:
        _LOGGER.warning(
            "Parcel API returned HTTP %s while checking the key",
            response.status_code,
        )
        return "cannot_connect"

    try:
        payload = response.json()
    except ValueError:
        payload = None

    if (
        not response.ok
        or not isinstance(payload, dict)
        or not payload.get("success", True)
    ):
        _LOGGER.warning(
            "Parcel API did not accept the key check (HTTP %s): %s",
            response.status_code,
            payload.get("error_message") if isinstance(payload, dict) else None,
        )
        return "unknown"

    return None


async def _async_validate_api_key(hass: HomeAssistant, api_key: str) -> str | None:
    """Check a key without breaking the 429 cooldown. Returns an error key or None."""
    if rate_limit_active():
        return "rate_limited"
    return await hass.async_add_executor_job(_check_api_key, api_key)


class ParcelAppConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    CONNECTION_CLASS = config_entries.CONN_CLASS_CLOUD_POLL

    async def async_step_user(self, user_input=None):
        if user_input is None:
            return self.async_show_form(
                step_id="user",
                data_schema=STEP_USER_DATA_SCHEMA,
            )

        return self.async_create_entry(
            title="Parcel App",
            data={
                CONF_API_KEY: user_input[CONF_API_KEY],
                CONF_FILTER_MODE: user_input[CONF_FILTER_MODE],
            },
        )

    async def async_step_reconfigure(self, user_input=None):
        """Replace the API key and/or switch the filter mode of an existing entry."""
        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        if entry is None:
            return self.async_abort(reason="entry_not_found")

        current_key = entry.data.get(CONF_API_KEY)
        filter_mode = entry.data.get(CONF_FILTER_MODE) or DEFAULT_FILTER_MODE
        errors = {}

        if user_input is not None:
            filter_mode = user_input[CONF_FILTER_MODE]
            # Blank means "keep the key I already have".
            new_key = (user_input.get(CONF_API_KEY) or "").strip()

            if new_key and new_key != current_key:
                error = await _async_validate_api_key(self.hass, new_key)
                if error == "invalid_auth":
                    errors[CONF_API_KEY] = error
                elif error:
                    errors["base"] = error

            if not errors:
                return self.async_update_reload_and_abort(
                    entry,
                    data={
                        **entry.data,
                        CONF_API_KEY: new_key or current_key,
                        CONF_FILTER_MODE: filter_mode,
                    },
                    reason="reconfigure_successful",
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_reconfigure_schema(filter_mode),
            errors=errors,
        )
