"""Runtime state management for CUK WiFi HA."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event

from .const import HANDSHAKE_PORT_PAIRS, PORT_ENTITY_CONFIG
from .decoder import (
    HandshakePortResult,
    PortDecodeResult,
    decode_handshake_value,
    decode_port_value,
)


class CukWifiHaRuntime:
    """Keep decoded source entity state in sync."""

    def __init__(self, hass: HomeAssistant, entry_data: dict[str, Any]) -> None:
        """Initialize runtime state."""
        self.hass = hass
        self._entry_data = entry_data
        self._listeners: set[Callable[[], None]] = set()
        self._decoded: dict[str, PortDecodeResult | None] = {}
        self._availability: dict[str, bool] = {}
        self._handshake: dict[str, HandshakePortResult | None] = {}
        self._unsub_state_change: Callable[[], None] | None = None

        self.source_entities: dict[str, str] = {
            port_key: entry_data.get(config_key, "")
            for port_key, config_key in PORT_ENTITY_CONFIG.items()
        }

        self._handshake_entity_map: dict[str, tuple[str, str]] = {}
        for config_key, ports in HANDSHAKE_PORT_PAIRS.items():
            entity_id = entry_data.get(config_key, "")
            if entity_id:
                self._handshake_entity_map[entity_id] = ports

    async def async_start(self) -> None:
        """Start listening to source entity changes."""
        for port_key, entity_id in self.source_entities.items():
            self._update_from_state(port_key, self.hass.states.get(entity_id))

        for entity_id, (high_port, low_port) in self._handshake_entity_map.items():
            self._update_handshake_from_state(
                entity_id, high_port, low_port, self.hass.states.get(entity_id)
            )

        tracked_entities = list(self.source_entities.values()) + list(
            self._handshake_entity_map.keys()
        )
        self._unsub_state_change = async_track_state_change_event(
            self.hass,
            tracked_entities,
            self._async_handle_state_change,
        )

    async def async_stop(self) -> None:
        """Stop listeners."""
        if self._unsub_state_change is not None:
            self._unsub_state_change()
            self._unsub_state_change = None

        self._listeners.clear()

    @callback
    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Register a listener for decoded state changes."""
        self._listeners.add(listener)

        def _remove_listener() -> None:
            self._listeners.discard(listener)

        return _remove_listener

    @callback
    def decoded_for_port(self, port_key: str) -> PortDecodeResult | None:
        """Return decoded data for the requested port."""
        return self._decoded.get(port_key)

    @callback
    def handshake_for_port(self, port_key: str) -> HandshakePortResult | None:
        """Return decoded handshake data for the requested port."""
        return self._handshake.get(port_key)

    @callback
    def handshake_source_entity(self, port_key: str) -> str | None:
        """Return the handshake source entity id for a port, if configured."""
        for entity_id, (high_port, low_port) in self._handshake_entity_map.items():
            if port_key in (high_port, low_port):
                return entity_id
        return None

    @callback
    def is_port_available(self, port_key: str) -> bool:
        """Return availability for the requested port."""
        return self._availability.get(port_key, False)

    @callback
    def _notify_listeners(self) -> None:
        """Notify all listeners that data changed."""
        for listener in tuple(self._listeners):
            listener()

    @callback
    def _update_from_state(self, port_key: str, state: Any) -> None:
        """Decode a Home Assistant state object."""
        if state is None or state.state in ("unknown", "unavailable", None):
            self._availability[port_key] = False
            self._decoded[port_key] = None
            return

        try:
            self._decoded[port_key] = decode_port_value(state.state)
            self._availability[port_key] = True
        except (TypeError, ValueError):
            self._decoded[port_key] = None
            self._availability[port_key] = False

    @callback
    def _update_handshake_from_state(
        self,
        entity_id: str,
        high_port: str,
        low_port: str,
        state: Any,
    ) -> None:
        """Decode a handshake state object into two port results."""
        if state is None or state.state in ("unknown", "unavailable", None):
            self._handshake[high_port] = None
            self._handshake[low_port] = None
            return

        try:
            high_result, low_result = decode_handshake_value(state.state)
            self._handshake[high_port] = high_result
            self._handshake[low_port] = low_result
        except (TypeError, ValueError):
            self._handshake[high_port] = None
            self._handshake[low_port] = None

    @callback
    def _async_handle_state_change(
        self, event: Event[EventStateChangedData]
    ) -> None:
        """Handle source entity state changes."""
        entity_id = event.data["entity_id"]
        new_state = event.data.get("new_state")

        for port_key, source_entity_id in self.source_entities.items():
            if entity_id == source_entity_id:
                self._update_from_state(port_key, new_state)
                self._notify_listeners()
                return

        if entity_id in self._handshake_entity_map:
            high_port, low_port = self._handshake_entity_map[entity_id]
            self._update_handshake_from_state(entity_id, high_port, low_port, new_state)
            self._notify_listeners()
