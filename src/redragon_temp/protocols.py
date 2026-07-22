"""
Device protocols and supported hardware registry.

This module contains the database of known compatible devices and the
protocol implementations for communicating with them via HID.

To add a new device:
  1. Find the VID/PID using `lsusb`
  2. Add an entry to SUPPORTED_DEVICES
  3. Implement the protocol builder function
  4. Test with `redragon-temp --debug --once`
"""


# ---------------------------------------------------------------------------
# Supported devices registry
# ---------------------------------------------------------------------------

SUPPORTED_DEVICES = {
    (0x5131, 0x2007): {
        "name": "Redragon CC-1013",
        "protocol": "redragon_temp_v1",
        "description": "Tower cooler with RGB fan and HID LCD temperature display",
        # The USB controller in this cooler identifies as a magnetic card reader.
        # In lsusb it appears as: "MSR MSR-101U Mini HID magnetic card reader"
        # This is because the chip (VID 0x5131) was originally designed for card
        # readers and was repurposed by the OEM. Don't ask. 💀
        "usb_descriptor": "MSR MSR-101U Mini HID magnetic card reader",
    },
}


# ---------------------------------------------------------------------------
# Protocol builders
# ---------------------------------------------------------------------------

def _build_redragon_temp_v1(temperature: int) -> list[int]:
    """
    Build HID report for the Redragon LCD Cooler (redragon_temp_v1).

    Report format:
      [0x00, 0xAA, temp]

    Where:
      0x00 = Report ID
      0xAA = Temperature display command
      temp = CPU temperature in degrees Celsius (0-127)

    Args:
        temperature: CPU temperature in °C. Clamped to 0-127.

    Returns:
        List of bytes to send as HID report.
    """
    temp = max(0, min(127, temperature))
    return [0x00, 0xAA, temp]


# Map protocol names to builder functions
_PROTOCOL_BUILDERS = {
    "redragon_temp_v1": _build_redragon_temp_v1,
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def build_report(protocol: str, temperature: int) -> list[int]:
    """
    Build an HID report for the given protocol and temperature.

    Args:
        protocol: Protocol identifier from SUPPORTED_DEVICES.
        temperature: CPU temperature in degrees Celsius.

    Returns:
        List of bytes to send as HID report.

    Raises:
        ValueError: If the protocol is unknown.
    """
    builder = _PROTOCOL_BUILDERS.get(protocol)
    if builder is None:
        raise ValueError(
            f"Unknown protocol: {protocol!r}. "
            f"Available: {', '.join(_PROTOCOL_BUILDERS.keys())}"
        )
    return builder(temperature)


def get_device_info(vid: int, pid: int) -> dict | None:
    """
    Look up device info by VID/PID.

    Args:
        vid: USB Vendor ID.
        pid: USB Product ID.

    Returns:
        Device info dict or None if not in the supported list.
    """
    return SUPPORTED_DEVICES.get((vid, pid))


def format_id(vid: int, pid: int) -> str:
    """Format VID:PID as a human-readable string."""
    return f"{vid:04x}:{pid:04x}"
