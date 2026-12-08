"""Constants for the CUK WiFi HA integration."""

from __future__ import annotations

import json
from pathlib import Path

DOMAIN = "cuk_wifi_ha"

# Source integration that exposes the raw uint32 port sensors.
XIAOMI_HOME_DOMAIN = "xiaomi_home"

CONF_DEVICE_NAME = "device_name"
CONF_PORT_C1 = "port_c1_entity"
CONF_PORT_C2 = "port_c2_entity"
CONF_PORT_C3 = "port_c3_entity"
CONF_PORT_A = "port_a_entity"

DEFAULT_DEVICE_NAME = "CUKTECH TA1208 AP01 Decoder"

PORT_C1 = "c1"
PORT_C2 = "c2"
PORT_C3 = "c3"
PORT_A = "a"

PORT_LABELS: dict[str, str] = {
    PORT_C1: "C1",
    PORT_C2: "C2",
    PORT_C3: "C3",
    PORT_A: "A",
}

PORT_ENTITY_CONFIG: dict[str, str] = {
    PORT_C1: CONF_PORT_C1,
    PORT_C2: CONF_PORT_C2,
    PORT_C3: CONF_PORT_C3,
    PORT_A: CONF_PORT_A,
}

CONF_PORT_C1C2_HANDSHAKE = "port_c1c2_handshake_entity"
CONF_PORT_C3A_HANDSHAKE = "port_c3a_handshake_entity"

HANDSHAKE_PORT_PAIRS: dict[str, tuple[str, str]] = {
    CONF_PORT_C1C2_HANDSHAKE: (PORT_C1, PORT_C2),
    CONF_PORT_C3A_HANDSHAKE: (PORT_C3, PORT_A),
}

PROTOCOL_MAP: dict[int, str] = {
    0x01: "pd",
    0x02: "dcp",
    0x03: "pd",
    0x05: "pd",
    0x06: "pd",
    0x08: "pd_pps",
    0x0A: "pd_fixed",
    0x30: "pd",
    0x60: "usb_a",
    0x70: "usb_a_qc",
    0x80: "pd",
    0x15: "AVS"
}

ATTR_SOURCE_ENTITY_ID = "source_entity_id"
ATTR_RAW_DECIMAL = "raw_decimal"
ATTR_RAW_HEX = "raw_hex"
ATTR_PROTOCOL_CODE = "protocol_code"
ATTR_BYTE_0 = "byte_0"
ATTR_BYTE_1 = "byte_1"
ATTR_BYTE_2 = "byte_2"
ATTR_BYTE_3 = "byte_3"
ATTR_HANDSHAKE_RAW_HEX = "handshake_raw_hex"

MANUFACTURER = "CUKTECH"
MODEL = "TA1208 + AP01"
SW_VERSION = json.loads(
    (Path(__file__).parent / "manifest.json").read_text(encoding="utf-8")
)["version"]
