"""Tests for the CUK WiFi HA decoder."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_PATH = ROOT / "custom_components" / "cuk_wifi_ha"


def _load_decoder():
    """Load the decoder module without importing Home Assistant."""
    custom_components = sys.modules.setdefault(
        "custom_components", types.ModuleType("custom_components")
    )
    if not hasattr(custom_components, "__path__"):
        custom_components.__path__ = []

    package = sys.modules.setdefault(
        "custom_components.cuk_wifi_ha", types.ModuleType("custom_components.cuk_wifi_ha")
    )
    package.__path__ = [str(PACKAGE_PATH)]

    const_name = "custom_components.cuk_wifi_ha.const"
    const_spec = importlib.util.spec_from_file_location(
        const_name, PACKAGE_PATH / "const.py"
    )
    assert const_spec is not None and const_spec.loader is not None
    const_module = importlib.util.module_from_spec(const_spec)
    sys.modules[const_name] = const_module
    const_spec.loader.exec_module(const_module)

    decoder_name = "custom_components.cuk_wifi_ha.decoder"
    decoder_spec = importlib.util.spec_from_file_location(
        decoder_name, PACKAGE_PATH / "decoder.py"
    )
    assert decoder_spec is not None and decoder_spec.loader is not None
    decoder_module = importlib.util.module_from_spec(decoder_spec)
    sys.modules[decoder_name] = decoder_module
    decoder_spec.loader.exec_module(decoder_module)
    return decoder_module


_decoder = _load_decoder()
decode_port_value = _decoder.decode_port_value
decode_handshake_value = _decoder.decode_handshake_value


def test_decode_idle_value() -> None:
    """Idle ports decode as zeroed measurements."""
    decoded = decode_port_value(4864)

    assert decoded.raw_hex == "0x00001300"
    assert decoded.in_use is False
    assert decoded.protocol == "idle"
    assert decoded.protocol_code == 0x13
    assert decoded.current == 0.0
    assert decoded.voltage == 0.0
    assert decoded.power == 0.0


def test_decode_pd_fixed_value() -> None:
    """Known PD fixed values decode correctly."""
    decoded = decode_port_value(0xC81E0A01)

    assert decoded.in_use is True
    assert decoded.protocol == "pd_fixed"
    assert decoded.protocol_code == 0x0A
    assert decoded.current == 3.0
    assert decoded.voltage == 20.0
    assert decoded.power == 60.0


def test_decode_pps_value() -> None:
    """Known PPS values decode correctly."""
    decoded = decode_port_value(0xC8280801)

    assert decoded.in_use is True
    assert decoded.protocol == "pd_pps"
    assert decoded.current == 4.0
    assert decoded.voltage == 20.0
    assert decoded.power == 80.0


def test_unknown_protocol_is_preserved() -> None:
    """Unknown protocol codes are surfaced for debugging."""
    decoded = decode_port_value(0x33092201)

    assert decoded.in_use is True
    assert decoded.protocol == "unknown_0x22"


def test_decode_string_input() -> None:
    """Home Assistant states arrive as strings and must decode identically."""
    decoded = decode_port_value("3357411841")

    assert decoded.raw_hex == "0xC81E0A01"
    assert decoded.in_use is True
    assert decoded.protocol == "pd_fixed"
    assert decoded.current == 3.0
    assert decoded.voltage == 20.0
    assert decoded.power == 60.0


def test_decode_float_and_whitespace_input() -> None:
    """Floats and padded strings normalize to the same uint32."""
    assert decode_port_value(0xC81E0A01).raw_decimal == decode_port_value(
        "  3357411841.0\n"
    ).raw_decimal


def test_negative_value_wraps_to_uint32() -> None:
    """Negative raw values are masked into the uint32 range."""
    decoded = decode_port_value(-1)

    assert decoded.raw_decimal == 0xFFFFFFFF
    assert decoded.raw_hex == "0xFFFFFFFF"
    assert decoded.in_use is True
    assert decoded.byte_0 == 0xFF
    assert decoded.byte_3 == 0xFF


def test_idle_byte_is_the_in_use_flag() -> None:
    """Only byte_0 drives in_use; a non-zero protocol byte alone is still idle."""
    decoded = decode_port_value(0x00001300)

    assert decoded.protocol_code == 0x13
    assert decoded.in_use is False
    assert decoded.protocol == "idle"


def test_max_uint32_decodes_without_overflow() -> None:
    """The largest uint32 decodes every byte to 0xFF without overflow."""
    decoded = decode_port_value(0xFFFFFFFF)

    assert decoded.in_use is True
    assert (decoded.byte_0, decoded.byte_1, decoded.byte_2, decoded.byte_3) == (
        0xFF,
        0xFF,
        0xFF,
        0xFF,
    )
    assert decoded.current == 25.5
    assert decoded.voltage == 25.5


def test_decode_dcp_protocol() -> None:
    """Protocol code 0x02 decodes as dcp (standard 5V 2.4A)."""
    decoded = decode_port_value(0x32180201)

    assert decoded.in_use is True
    assert decoded.protocol == "dcp"
    assert decoded.protocol_code == 0x02
    assert decoded.current == 2.4
    assert decoded.voltage == 5.0
    assert decoded.power == 12.0


def test_decode_handshake_c1_c2() -> None:
    """C1/C2 handshake (9830550) splits into two identical 16-bit masks."""
    high, low = decode_handshake_value(9830550)

    assert high.raw_hex == "0x0096"
    assert low.raw_hex == "0x0096"
    assert high.protocols == ("pd", "dcp", "unknown_0x04", "unknown_0x07")
    assert low.protocols == high.protocols


def test_decode_handshake_zero() -> None:
    """A zero handshake means no capabilities on either port."""
    high, low = decode_handshake_value(0)

    assert high.raw_hex == "0x0000"
    assert low.raw_hex == "0x0000"
    assert high.protocols == ()
    assert low.protocols == ()


def test_decode_handshake_c3_a() -> None:
    """C3/A handshake (21692416) splits into C3 capabilities and empty A."""
    high, low = decode_handshake_value(21692416)

    assert high.raw_hex == "0x014B"
    assert low.raw_hex == "0x0000"
    assert high.protocols == ("unknown_0x00", "pd", "pd_pps")
    assert low.protocols == ()


def test_decode_handshake_string_input() -> None:
    """Home Assistant states arrive as strings and must decode identically."""
    high, _ = decode_handshake_value("9830550")

    assert high.raw_hex == "0x0096"
    assert "pd" in high.protocols
    assert "dcp" in high.protocols


def test_decode_handshake_deduplicates_protocols() -> None:
    """Multiple PD protocol codes collapse to a single 'pd' entry."""
    high, _ = decode_handshake_value(21692416)

    assert high.protocols.count("pd") == 1
