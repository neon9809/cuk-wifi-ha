"""Sensor platform for CUK WiFi HA."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfElectricCurrent, UnitOfElectricPotential, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    ATTR_BYTE_0,
    ATTR_BYTE_1,
    ATTR_BYTE_2,
    ATTR_BYTE_3,
    ATTR_HANDSHAKE_RAW_HEX,
    ATTR_PROTOCOL_CODE,
    ATTR_RAW_DECIMAL,
    ATTR_RAW_HEX,
    ATTR_SOURCE_ENTITY_ID,
    DOMAIN,
    PORT_LABELS,
)
from .runtime import CukWifiHaRuntime
from .entity import CukWifiHaBaseEntity


@dataclass(frozen=True, kw_only=True)
class CukWifiHaSensorDescription(SensorEntityDescription):
    """Description of a decoded sensor."""

    value_key: str


SENSOR_DESCRIPTIONS: tuple[CukWifiHaSensorDescription, ...] = (
    CukWifiHaSensorDescription(
        key="voltage",
        translation_key="voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_key="voltage",
    ),
    CukWifiHaSensorDescription(
        key="current",
        translation_key="current",
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_key="current",
    ),
    CukWifiHaSensorDescription(
        key="power",
        translation_key="power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_key="power",
    ),
    CukWifiHaSensorDescription(
        key="protocol",
        translation_key="protocol",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:usb-port",
        value_key="protocol",
    ),
    CukWifiHaSensorDescription(
        key="raw_hex",
        translation_key="raw_hex",
        entity_registry_enabled_default=False,
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:code-braces",
        value_key="raw_hex",
    ),
)

HANDSHAKE_DESCRIPTION = CukWifiHaSensorDescription(
    key="supported_protocols",
    translation_key="supported_protocols",
    entity_category=EntityCategory.DIAGNOSTIC,
    icon="mdi:format-list-bulleted",
    value_key="supported_protocols",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up decoded sensors from a config entry."""
    runtime: CukWifiHaRuntime = hass.data[DOMAIN][entry.entry_id]

    entities: list[CukWifiHaPortSensor | CukWifiHaHandshakeSensor] = []
    for port_key in PORT_LABELS:
        for description in SENSOR_DESCRIPTIONS:
            entities.append(CukWifiHaPortSensor(entry, runtime, port_key, description))
        entities.append(
            CukWifiHaHandshakeSensor(entry, runtime, port_key, HANDSHAKE_DESCRIPTION)
        )

    async_add_entities(entities)


class CukWifiHaPortSensor(CukWifiHaBaseEntity, SensorEntity):
    """Represent one decoded port sensor."""

    entity_description: CukWifiHaSensorDescription

    def __init__(
        self,
        entry: ConfigEntry,
        runtime: CukWifiHaRuntime,
        port_key: str,
        description: CukWifiHaSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(entry, runtime, port_key)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{port_key}_{description.key}"
        self._attr_translation_placeholders = {"port": PORT_LABELS[port_key]}

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        decoded = self._decoded
        if decoded is None:
            return None

        return getattr(decoded, self.entity_description.value_key)

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        """Return diagnostic raw bytes on the raw_hex diagnostic entity."""
        if self.entity_description.key != "raw_hex":
            return None

        decoded = self._decoded
        if decoded is None:
            return None

        return {
            ATTR_SOURCE_ENTITY_ID: self._runtime.source_entities[self._port_key],
            ATTR_RAW_DECIMAL: decoded.raw_decimal,
            ATTR_RAW_HEX: decoded.raw_hex,
            ATTR_PROTOCOL_CODE: decoded.protocol_code,
            ATTR_BYTE_0: decoded.byte_0,
            ATTR_BYTE_1: decoded.byte_1,
            ATTR_BYTE_2: decoded.byte_2,
            ATTR_BYTE_3: decoded.byte_3,
        }


class CukWifiHaHandshakeSensor(CukWifiHaBaseEntity, SensorEntity):
    """Represent supported-protocols decoded from the handshake field."""

    entity_description: CukWifiHaSensorDescription

    def __init__(
        self,
        entry: ConfigEntry,
        runtime: CukWifiHaRuntime,
        port_key: str,
        description: CukWifiHaSensorDescription,
    ) -> None:
        """Initialize the handshake sensor."""
        super().__init__(entry, runtime, port_key)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{port_key}_{description.key}"
        self._attr_translation_placeholders = {"port": PORT_LABELS[port_key]}

    @property
    def available(self) -> bool:
        """Return True if handshake data is present for this port."""
        return self._runtime.handshake_for_port(self._port_key) is not None

    @property
    def native_value(self) -> Any:
        """Return the supported protocols as a comma-separated string."""
        handshake = self._runtime.handshake_for_port(self._port_key)
        if handshake is None or not handshake.protocols:
            return None
        return ", ".join(handshake.protocols)

    @property
    def extra_state_attributes(self) -> Mapping[str, Any] | None:
        """Return the raw handshake hex and source entity for traceability."""
        handshake = self._runtime.handshake_for_port(self._port_key)
        if handshake is None:
            return None
        return {
            ATTR_HANDSHAKE_RAW_HEX: handshake.raw_hex,
            ATTR_SOURCE_ENTITY_ID: self._runtime.handshake_source_entity(self._port_key),
        }
