"""
Command-line interface for Redragon Temperature Tool.

Usage:
  redragon-temp              # Main loop: send temp every 2s
  redragon-temp --once       # Send temperature once and exit
  redragon-temp --device     # Show detected compatible devices
  redragon-temp --debug      # Verbose mode with HID/sensor details
  redragon-temp --interval 5 # Override update interval (seconds)
"""

import argparse
import signal
import sys
import time

from . import __version__, __description__
from .protocols import build_report, format_id
from .temperature import find_cpu_sensor, get_cpu_temperature, get_sensor_name
from .hid_device import find_device, list_supported_devices, open_device, send_report, close_device


# ---------------------------------------------------------------------------
# Globals for signal handling
# ---------------------------------------------------------------------------

_device_handle = None
_running = True


def _signal_handler(signum, frame):
    """Handle SIGINT/SIGTERM for clean shutdown."""
    global _running
    _running = False


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_device():
    """Show supported devices and their connection status."""
    devices = list_supported_devices()

    print("Redragon Linux HID Temperature Tool — Supported Devices\n")

    if not devices:
        print("  No devices in the supported list.")
        print("  This is a bug — the built-in registry is empty.")
        return 1

    for dev in devices:
        status = "✓ Connected" if dev["connected"] else "✗ Not found"
        vid_pid = format_id(dev["vid"], dev["pid"])
        print(f"  [{status}]  {vid_pid}  {dev['name']}")
        if dev["description"]:
            print(f"             {dev['description']}")
        if dev.get("usb_descriptor"):
            print(f"             lsusb: {dev['usb_descriptor']}")
        print()

    if not any(d["connected"] for d in devices):
        print("No compatible device detected.")
        print("Make sure your Redragon cooler is connected via USB.")
        print("\nTo find your device's VID/PID, run: lsusb")
        print("Note: It may show up as a 'card reader'. That's normal. 💀")

    return 0


def cmd_once(debug: bool = False):
    """Send the temperature to the device once and exit."""
    return _send_temperature(debug=debug, once=True)


def cmd_loop(interval: int = 2, debug: bool = False):
    """Main loop: read temp, send to device, repeat."""
    return _send_temperature(debug=debug, once=False, interval=interval)


def _send_temperature(debug: bool, once: bool, interval: int = 2):
    """
    Core logic: find device, read temp, send report.

    Args:
        debug: If True, print verbose information.
        once: If True, send once and exit. Otherwise loop.
        interval: Seconds between updates (only used if once=False).
    """
    global _device_handle, _running
    _running = True

    # --- Find CPU sensor ---
    try:
        sensor_path = find_cpu_sensor()
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    sensor_name = get_sensor_name(sensor_path)

    if debug:
        print(f"CPU sensor:  {sensor_name}")
        print(f"Sensor path: {sensor_path}")
        print()

    # --- Find HID device ---
    dev_info = find_device()
    if dev_info is None:
        print("Redragon Temperature Tool\n")
        from .protocols import SUPPORTED_DEVICES
        for (vid, pid) in SUPPORTED_DEVICES:
            print(f"  Device {format_id(vid, pid)} not found.")
        print("\nMake sure your Redragon cooler is connected via USB.")
        return 1

    if debug:
        print(f"Device:      {dev_info['name']}")
        print(f"VID/PID:     {format_id(dev_info['vid'], dev_info['pid'])}")
        print(f"HID path:    {dev_info['path']}")
        print(f"Protocol:    {dev_info['protocol']}")
        if dev_info.get("manufacturer"):
            print(f"Manufacturer: {dev_info['manufacturer']}")
        if dev_info.get("product"):
            print(f"Product:     {dev_info['product']}")
        print()

    # --- Open device ---
    try:
        _device_handle = open_device(dev_info["path"])
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if not once and not debug:
        print(
            f"Redragon Temperature Tool v{__version__}\n"
            f"Device:  {dev_info['name']} ({format_id(dev_info['vid'], dev_info['pid'])})\n"
            f"Sensor:  {sensor_name} ({sensor_path})\n"
            f"Interval: {interval}s\n"
            f"Sending temperature... (Ctrl+C to stop)\n"
        )

    try:
        while _running:
            # Read temperature
            try:
                temp = get_cpu_temperature(sensor_path)
            except RuntimeError as e:
                print(f"Warning: {e}", file=sys.stderr)
                if once:
                    return 1
                time.sleep(interval)
                continue

            # Build and send report
            report = build_report(dev_info["protocol"], temp)

            if debug:
                report_hex = " ".join(f"0x{b:02X}" for b in report)
                print(f"  Temp: {temp}°C  →  Report: [{report_hex}]")

            success = send_report(_device_handle, report)
            if not success:
                print("Warning: Failed to send report.", file=sys.stderr)
                if once:
                    return 1
                # Try to reconnect
                close_device(_device_handle)
                time.sleep(interval)
                dev_info = find_device()
                if dev_info:
                    try:
                        _device_handle = open_device(dev_info["path"])
                    except RuntimeError:
                        pass
                continue

            if once:
                if not debug:
                    print(f"Sent: {temp}°C to {dev_info['name']}")
                return 0

            time.sleep(interval)

    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        close_device(_device_handle)
        _device_handle = None

    return 0


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    """Main entry point for the CLI."""
    signal.signal(signal.SIGINT, _signal_handler)
    signal.signal(signal.SIGTERM, _signal_handler)

    parser = argparse.ArgumentParser(
        prog="redragon-temp",
        description=__description__,
        epilog=(
            "Examples:\n"
            "  redragon-temp              Start sending temperature (loop)\n"
            "  redragon-temp --once       Send once and exit\n"
            "  redragon-temp --device     List compatible devices\n"
            "  redragon-temp --debug      Show verbose HID/sensor info\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"redragon-temp {__version__}",
    )

    parser.add_argument(
        "--once",
        action="store_true",
        help="Send temperature once and exit",
    )

    parser.add_argument(
        "--device",
        action="store_true",
        help="Show detected compatible devices and exit",
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="Show verbose debug information",
    )

    parser.add_argument(
        "--interval",
        type=int,
        default=2,
        metavar="SEC",
        help="Update interval in seconds (default: 2)",
    )

    args = parser.parse_args()

    # --device: just list devices and exit
    if args.device:
        sys.exit(cmd_device())

    # --once: send once
    if args.once:
        sys.exit(cmd_once(debug=args.debug))

    # Default: main loop
    sys.exit(cmd_loop(interval=args.interval, debug=args.debug))


if __name__ == "__main__":
    main()
