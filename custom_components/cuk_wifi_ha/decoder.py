"""Decode helpers for CUKTECH TA1208 AP01 port values."""

from __future__ import annotations

from dataclasses import dataclass

from .const import PROTOCOL_MAP


@dataclass(slots=True, frozen=True)
class PortDecodeResult:
    """Decoded data for one charging port."""

    raw_decimal: int
    raw_hex: str
    in_use: bool
    protocol_code: int
    protocol: str
    current: float
    voltage: float
    power: float
    byte_0: int
    byte_1: int
    byte_2: int
    byte_3: int


def _normalize_raw_value(raw_value: str | int | float) -> int:
    """Normalize a Home Assistant state value into uint32."""
    if isinstance(raw_value, str):
        value = int(float(raw_value.strip()))
    elif isinstance(raw_value, float):
        value = int(raw_value)
    else:
        value = int(raw_value)

    return value & 0xFFFFFFFF


def decode_port_value(raw_value: str | int | float) -> PortDecodeResult:
    """Decode a raw uint32 port value."""
    raw_decimal = _normalize_raw_value(raw_value)

    byte_0 = raw_decimal & 0xFF
    byte_1 = (raw_decimal >> 8) & 0xFF
    byte_2 = (raw_decimal >> 16) & 0xFF
    byte_3 = (raw_decimal >> 24) & 0xFF

    in_use = byte_0 != 0

    if not in_use:
        return PortDecodeResult(
            raw_decimal=raw_decimal,
            raw_hex=f"0x{raw_decimal:08X}",
            in_use=False,
            protocol_code=byte_1,
            protocol="idle",
            current=0.0,
            voltage=0.0,
            power=0.0,
            byte_0=byte_0,
            byte_1=byte_1,
            byte_2=byte_2,
            byte_3=byte_3,
        )

    current = round(byte_2 / 10.0, 1)
    voltage = round(byte_3 / 10.0, 1)
    power = round((byte_2 / 10.0) * (byte_3 / 10.0), 2)

    return PortDecodeResult(
        raw_decimal=raw_decimal,
        raw_hex=f"0x{raw_decimal:08X}",
        in_use=True,
        protocol_code=byte_1,
        protocol=PROTOCOL_MAP.get(byte_1, f"unknown_0x{byte_1:02X}"),
        current=current,
        voltage=voltage,
        power=power,
        byte_0=byte_0,
        byte_1=byte_1,
        byte_2=byte_2,
        byte_3=byte_3,
    )


@dataclass(slots=True, frozen=True)
class HandshakePortResult:
    """Decoded handshake/capability data for one charging port."""

    raw_hex: str
    protocols: tuple[str, ...]


def _decode_handshake_port(value: int) -> HandshakePortResult:
    """Decode a 16-bit handshake bitmask into supported protocols.

    Bit N being set indicates support for protocol code N.
    """
    protocols: list[str] = []
    seen: set[str] = set()
    for bit in range(16):
        if value & (1 << bit):
            name = PROTOCOL_MAP.get(bit, f"unknown_0x{bit:02X}")
            if name not in seen:
                protocols.append(name)
                seen.add(name)
    return HandshakePortResult(
        raw_hex=f"0x{value:04X}",
        protocols=tuple(protocols),
    )


def decode_handshake_value(
    raw_value: str | int | float,
) -> tuple[HandshakePortResult, HandshakePortResult]:
    """Decode a handshake uint32 into (high_port, low_port) results.

    The high 16 bits belong to the first port (C1 or C3),
    the low 16 bits to the second port (C2 or A).
    """
    value = _normalize_raw_value(raw_value)
    high = (value >> 16) & 0xFFFF
    low = value & 0xFFFF
    return _decode_handshake_port(high), _decode_handshake_port(low)
