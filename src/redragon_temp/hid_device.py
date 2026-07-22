"""
HID device management for Redragon coolers.

Handles device discovery, connection, communication, and cleanup.
All functions provide clean error messages — no raw tracebacks.
"""

import sys

try:
    import hid
except ImportError:
    print(
        "Error: 'hid' Python package is not installed.\n"
        "\n"
        "Install it with:\n"
        "  pip install hid\n"
        "\n"
        "You may also need the system hidapi library:\n"
        "  Ubuntu/Debian: sudo apt install libhidapi-hidraw0\n"
        "  Arch Linux:    sudo pacman -S hidapi\n"
        "  Fedora:        sudo dnf install hidapi",
        file=sys.stderr,
    )
    sys.exit(1)

from .protocols import SUPPORTED_DEVICES, format_id


def find_device() -> dict | None:
    """
    Scan for a supported Redragon device.

    Enumerates all connected HID devices and checks against the
    SUPPORTED_DEVICES registry.

    Returns:
        Dict with keys: 'vid', 'pid', 'path', 'name', 'protocol',
        'description', 'manufacturer', 'product'
        or None if no supported device is found.
    """
    try:
        all_devices = hid.enumerate()
    except Exception as e:
        print(f"Error enumerating HID devices: {e}", file=sys.stderr)
        return None

    for dev in all_devices:
        vid = dev.get("vendor_id", 0)
        pid = dev.get("product_id", 0)
        key = (vid, pid)

        if key in SUPPORTED_DEVICES:
            info = SUPPORTED_DEVICES[key]
            return {
                "vid": vid,
                "pid": pid,
                "path": dev.get("path", b""),
                "name": info["name"],
                "protocol": info["protocol"],
                "description": info.get("description", ""),
                "manufacturer": dev.get("manufacturer_string", ""),
                "product": dev.get("product_string", ""),
            }

    return None


def list_supported_devices() -> list[dict]:
    """
    List all supported devices and their connection status.

    Returns:
        List of dicts with device info and 'connected' boolean.
    """
    try:
        all_hid = hid.enumerate()
    except Exception:
        all_hid = []

    connected_ids = {
        (d.get("vendor_id", 0), d.get("product_id", 0))
        for d in all_hid
    }

    result = []
    for (vid, pid), info in SUPPORTED_DEVICES.items():
        result.append({
            "vid": vid,
            "pid": pid,
            "name": info["name"],
            "protocol": info["protocol"],
            "description": info.get("description", ""),
            "usb_descriptor": info.get("usb_descriptor", ""),
            "connected": (vid, pid) in connected_ids,
        })
    return result


def open_device(path: bytes) -> "hid.Device":
    """
    Open an HID device by path.

    Args:
        path: HID device path (bytes) from find_device().

    Returns:
        Opened hid.Device handle.

    Raises:
        RuntimeError: If the device cannot be opened.
    """
    try:
        device = hid.Device(path=path)
        return device
    except Exception as e:
        error_msg = str(e).lower()
        if "permission" in error_msg or "access" in error_msg:
            raise RuntimeError(
                "Permission denied opening HID device.\n"
                "\n"
                "Make sure the udev rule is installed:\n"
                "  sudo cp udev/99-redragon-cooler.rules "
                "/etc/udev/rules.d/\n"
                "  sudo udevadm control --reload-rules\n"
                "  sudo udevadm trigger\n"
                "\n"
                "Then unplug and replug the device.\n"
                "\n"
                "Verify permissions with:\n"
                "  ls -l /dev/hidraw*"
            )
        raise RuntimeError(f"Failed to open HID device: {e}")


def send_report(device: "hid.Device", report: list[int]) -> bool:
    """
    Send an HID report to the device.

    Args:
        device: Open hid.Device handle.
        report: List of bytes to send.

    Returns:
        True if the report was sent successfully, False otherwise.
    """
    try:
        device.write(bytes(report))
        return True
    except Exception as e:
        print(f"Error sending HID report: {e}", file=sys.stderr)
        return False


def close_device(device: "hid.Device") -> None:
    """
    Safely close an HID device.

    Args:
        device: HID device handle to close. Can be None.
    """
    if device is None:
        return
    try:
        device.close()
    except Exception:
        pass  # Best effort — device may already be disconnected
