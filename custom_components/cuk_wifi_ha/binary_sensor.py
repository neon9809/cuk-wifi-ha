"""Binary sensor platform for CUK WiFi HA."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, PORT_LABELS
from .runtime import CukWifiHaRuntime
from .entity import CukWifiHaBaseEntity


@dataclass(frozen=True, kw_only=True)
class CukWifiHaBinarySensorDescription(BinarySensorEntityDescription):
    """Description of a decoded binary sensor."""


IN_USE_DESCRIPTION = CukWifiHaBinarySensorDescription(
    key="in_use",
    translation_key="in_use",
    device_class=BinarySensorDeviceClass.PLUG,
    icon="mdi:power-plug",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up decoded binary sensors from a config entry."""
    runtime: CukWifiHaRuntime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            CukWifiHaPortBinarySensor(entry, runtime, port_key, IN_USE_DESCRIPTION)
            for port_key in PORT_LABELS
        ]
    )


class CukWifiHaPortBinarySensor(CukWifiHaBaseEntity, BinarySensorEntity):
    """Represent one decoded port binary sensor."""

    entity_description: CukWifiHaBinarySensorDescription

    def __init__(
        self,
        entry: ConfigEntry,
        runtime: CukWifiHaRuntime,
        port_key: str,
        description: CukWifiHaBinarySensorDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(entry, runtime, port_key)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{port_key}_{description.key}"
        self._attr_translation_placeholders = {"port": PORT_LABELS[port_key]}

    @property
    def is_on(self) -> bool | None:
        """Return whether the port is currently in use."""
        decoded = self._decoded
        if decoded is None:
            return None

        return decoded.in_use
