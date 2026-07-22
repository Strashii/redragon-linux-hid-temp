"""
CPU temperature reading via Linux hwmon.

Dynamically discovers the correct CPU temperature sensor by scanning
/sys/class/hwmon/ for known sensor drivers, avoiding hardcoded paths
like hwmon3 that change between machines.
"""

import os
import sys

# Known CPU temperature sensor driver names, in order of preference.
# k10temp  = AMD Zen / Ryzen
# coretemp = Intel Core series
# zenpower = Community AMD Zen driver (alternative to k10temp)
KNOWN_CPU_SENSORS = ["k10temp", "coretemp", "zenpower"]

HWMON_BASE = "/sys/class/hwmon"


def find_cpu_sensor() -> str:
    """
    Find the sysfs path to a CPU temperature sensor.

    Scans /sys/class/hwmon/ entries for known CPU sensor drivers.
    Falls back to the first hwmon device with a temp1_input file
    if no known driver is found.

    Returns:
        Absolute path to the temp1_input file.

    Raises:
        RuntimeError: If no valid CPU temperature sensor is found.
    """
    if not os.path.isdir(HWMON_BASE):
        raise RuntimeError(
            f"hwmon directory not found: {HWMON_BASE}\n"
            "This system may not expose hardware monitoring via sysfs."
        )

    hwmon_entries = []
    try:
        hwmon_entries = sorted(os.listdir(HWMON_BASE))
    except PermissionError:
        raise RuntimeError(
            f"Permission denied reading {HWMON_BASE}.\n"
            "Try running with appropriate permissions."
        )

    # First pass: look for known CPU sensor drivers
    for target_name in KNOWN_CPU_SENSORS:
        for entry in hwmon_entries:
            name_path = os.path.join(HWMON_BASE, entry, "name")
            temp_path = os.path.join(HWMON_BASE, entry, "temp1_input")

            if not os.path.isfile(name_path):
                continue

            try:
                with open(name_path, "r") as f:
                    name = f.read().strip()
            except (PermissionError, OSError):
                continue

            if name == target_name and os.path.isfile(temp_path):
                return temp_path

    # Second pass: fallback to any hwmon with temp1_input
    for entry in hwmon_entries:
        temp_path = os.path.join(HWMON_BASE, entry, "temp1_input")
        if os.path.isfile(temp_path):
            return temp_path

    raise RuntimeError(
        "No CPU temperature sensor found.\n"
        "\n"
        "Checked /sys/class/hwmon/ for drivers: "
        f"{', '.join(KNOWN_CPU_SENSORS)}\n"
        "\n"
        "Make sure your kernel has hwmon support enabled.\n"
        "You can check available sensors with:\n"
        "  ls /sys/class/hwmon/*/name"
    )


def get_sensor_name(sensor_path: str) -> str:
    """
    Get the driver name for a sensor path.

    Args:
        sensor_path: Path to a temp1_input file.

    Returns:
        Driver name string, or "unknown" if not readable.
    """
    hwmon_dir = os.path.dirname(sensor_path)
    name_path = os.path.join(hwmon_dir, "name")

    try:
        with open(name_path, "r") as f:
            return f.read().strip()
    except (FileNotFoundError, PermissionError, OSError):
        return "unknown"


def get_cpu_temperature(sensor_path: str) -> int:
    """
    Read the current CPU temperature.

    The sysfs temp1_input file contains the temperature in
    millidegrees Celsius (e.g., 45000 = 45°C).

    Args:
        sensor_path: Path to the temp1_input file.

    Returns:
        Temperature in degrees Celsius as an integer.

    Raises:
        RuntimeError: If the temperature cannot be read.
    """
    try:
        with open(sensor_path, "r") as f:
            raw = f.read().strip()
    except FileNotFoundError:
        raise RuntimeError(
            f"Temperature sensor disappeared: {sensor_path}\n"
            "The hwmon device may have been reassigned. Restart the tool."
        )
    except PermissionError:
        raise RuntimeError(
            f"Permission denied reading: {sensor_path}\n"
            "Check file permissions or run with appropriate access."
        )
    except OSError as e:
        raise RuntimeError(f"Error reading temperature sensor: {e}")

    try:
        millidegrees = int(raw)
    except ValueError:
        raise RuntimeError(
            f"Invalid temperature value from sensor: {raw!r}\n"
            f"Expected integer (millidegrees), got garbage from: {sensor_path}"
        )

    return millidegrees // 1000
