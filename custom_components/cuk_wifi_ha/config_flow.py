"""Config flow for CUKTECH WiFi HA."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, selector

from .const import (
    CONF_DEVICE_NAME,
    CONF_PORT_A,
    CONF_PORT_C1,
    CONF_PORT_C1C2_HANDSHAKE,
    CONF_PORT_C2,
    CONF_PORT_C3,
    CONF_PORT_C3A_HANDSHAKE,
    DEFAULT_DEVICE_NAME,
    DOMAIN,
    XIAOMI_HOME_DOMAIN,
)
from .decoder import decode_handshake_value, decode_port_value

_PORT_KEYS = (CONF_PORT_C1, CONF_PORT_C2, CONF_PORT_C3, CONF_PORT_A)
_HANDSHAKE_KEYS = (CONF_PORT_C1C2_HANDSHAKE, CONF_PORT_C3A_HANDSHAKE)


def _selected_entities(user_input: dict[str, Any]) -> list[str]:
    """Return the source entities selected by the user in config order."""
    return [user_input[key] for key in _PORT_KEYS]


def _selected_optional_entities(user_input: dict[str, Any]) -> list[str]:
    """Return the optional handshake entities the user selected."""
    return [user_input[key] for key in _HANDSHAKE_KEYS if user_input.get(key)]


def _validation_error(user_input: dict[str, Any]) -> str | None:
    """Return an error key if the selection is invalid, else None."""
    selected_entities = _selected_entities(user_input)
    if any(not entity for entity in selected_entities):
        return "missing_entity"
    all_selected = selected_entities + _selected_optional_entities(user_input)
    if len(all_selected) != len(set(all_selected)):
        return "duplicate_entities"
    return None


def _check_decodable(
    hass: HomeAssistant, entity_id: str, decoder: Callable[[Any], Any]
) -> str | None:
    """Return an error key if the entity's current state cannot be decoded."""
    state = hass.states.get(entity_id)
    if state is None or state.state in ("unknown", "unavailable", None):
        return None
    try:
        decoder(state.state)
    except (TypeError, ValueError):
        return "undecodable_state"
    return None


def _validate_source_entities(
    hass: HomeAssistant, user_input: dict[str, Any]
) -> str | None:
    """Validate source entities come from Xiaomi Home and carry decodable state."""
    ent_reg = er.async_get(hass)
    all_entities = _selected_entities(user_input) + _selected_optional_entities(user_input)
    for entity_id in all_entities:
        entity_entry = ent_reg.async_get(entity_id)
        if entity_entry is None:
            return "unknown_entity"
        if entity_entry.platform != XIAOMI_HOME_DOMAIN:
            return "not_xiaomi_home"

    for entity_id in _selected_entities(user_input):
        if (error := _check_decodable(hass, entity_id, decode_port_value)) is not None:
            return error
    for entity_id in _selected_optional_entities(user_input):
        if (
            error := _check_decodable(hass, entity_id, decode_handshake_value)
        ) is not None:
            return error
    return None


def _build_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    """Build the user/options data schema, optionally pre-filled."""
    defaults = defaults or {}

    def _default(key: str, fallback: Any) -> Any:
        return defaults.get(key, fallback)

    return vol.Schema(
        {
            vol.Required(
                CONF_DEVICE_NAME, default=_default(CONF_DEVICE_NAME, DEFAULT_DEVICE_NAME)
            ): str,
            vol.Required(CONF_PORT_C1, default=_default(CONF_PORT_C1, "")): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor")
            ),
            vol.Required(CONF_PORT_C2, default=_default(CONF_PORT_C2, "")): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor")
            ),
            vol.Required(CONF_PORT_C3, default=_default(CONF_PORT_C3, "")): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor")
            ),
            vol.Required(CONF_PORT_A, default=_default(CONF_PORT_A, "")): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor")
            ),
            vol.Optional(
                CONF_PORT_C1C2_HANDSHAKE, default=_default(CONF_PORT_C1C2_HANDSHAKE, "")
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
            vol.Optional(
                CONF_PORT_C3A_HANDSHAKE, default=_default(CONF_PORT_C3A_HANDSHAKE, "")
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor")),
        }
    )


class CukWifiHaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for CUKTECH WiFi HA."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            if (error := _validation_error(user_input)) is not None:
                errors["base"] = error
            elif (
                error := _validate_source_entities(self.hass, user_input)
            ) is not None:
                errors["base"] = error
            else:
                selected_entities = _selected_entities(user_input)
                await self.async_set_unique_id("|".join(selected_entities))
                self._abort_if_unique_id_configured()
                title = user_input[CONF_DEVICE_NAME].strip() or DEFAULT_DEVICE_NAME
                return self.async_create_entry(title=title, data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema(),
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> CukWifiHaOptionsFlow:
        """Return the options flow handler."""
        return CukWifiHaOptionsFlow(config_entry)


class CukWifiHaOptionsFlow(config_entries.OptionsFlow):
    """Handle options (reconfigure) for CUKTECH WiFi HA."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize the options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the source entities and device name."""
        errors: dict[str, str] = {}

        if user_input is not None:
            if (error := _validation_error(user_input)) is not None:
                errors["base"] = error
            elif (
                error := _validate_source_entities(self.hass, user_input)
            ) is not None:
                errors["base"] = error
            else:
                selected_entities = _selected_entities(user_input)
                new_unique_id = "|".join(selected_entities)
                title = user_input[CONF_DEVICE_NAME].strip() or DEFAULT_DEVICE_NAME
                if (
                    new_unique_id != self._config_entry.unique_id
                    and self.hass.config_entries.async_entry_for_domain_unique_id(
                        DOMAIN, new_unique_id
                    )
                    is not None
                ):
                    errors["base"] = "unique_id_conflict"
                else:
                    self.hass.config_entries.async_update_entry(
                        self._config_entry,
                        data=user_input,
                        title=title,
                        unique_id=new_unique_id,
                    )
                    return self.async_create_entry(title="", data={})

        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(dict(self._config_entry.data)),
            errors=errors,
        )
