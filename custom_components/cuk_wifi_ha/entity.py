"""Shared entity helpers for CUK WiFi HA."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import (
    DOMAIN,
    MANUFACTURER,
    MODEL,
    SW_VERSION,
)
from .runtime import CukWifiHaRuntime
from .decoder import PortDecodeResult


class CukWifiHaBaseEntity(Entity):
    """Base entity for decoded charging port sensors."""

    _attr_has_entity_name = True

    def __init__(
        self,
        entry: ConfigEntry,
        runtime: CukWifiHaRuntime,
        port_key: str,
    ) -> None:
        """Initialize the base entity."""
        self._entry = entry
        self._runtime = runtime
        self._port_key = port_key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer=MANUFACTURER,
            model=MODEL,
            name=entry.title,
            sw_version=SW_VERSION,
            configuration_url="https://github.com/neon9809/cuk-wifi-ha",
        )

    async def async_added_to_hass(self) -> None:
        """Register update listener."""
        self.async_on_remove(self._runtime.add_listener(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        """Return True if the source entity currently has valid data."""
        return self._runtime.is_port_available(self._port_key)

    @property
    def _decoded(self) -> PortDecodeResult | None:
        """Return the decoded port data."""
        return self._runtime.decoded_for_port(self._port_key)
