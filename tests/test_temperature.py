"""Tests for the temperature module."""

import os
import tempfile
import pytest
from redragon_temp.temperature import (
    find_cpu_sensor,
    get_cpu_temperature,
    get_sensor_name,
    KNOWN_CPU_SENSORS,
)


class TestGetCpuTemperature:
    """Test temperature reading from sysfs files."""

    def test_read_normal_temperature(self, tmp_path):
        """Read a normal millidegree value."""
        temp_file = tmp_path / "temp1_input"
        temp_file.write_text("45000\n")
        assert get_cpu_temperature(str(temp_file)) == 45

    def test_read_high_temperature(self, tmp_path):
        """Read a high temperature value."""
        temp_file = tmp_path / "temp1_input"
        temp_file.write_text("95000\n")
        assert get_cpu_temperature(str(temp_file)) == 95

    def test_read_zero_temperature(self, tmp_path):
        """Read zero degrees."""
        temp_file = tmp_path / "temp1_input"
        temp_file.write_text("0\n")
        assert get_cpu_temperature(str(temp_file)) == 0

    def test_integer_division(self, tmp_path):
        """Millidegrees should be integer-divided (floor)."""
        temp_file = tmp_path / "temp1_input"
        temp_file.write_text("45999\n")
        assert get_cpu_temperature(str(temp_file)) == 45

    def test_missing_file_raises(self, tmp_path):
        """Missing sensor file should raise RuntimeError."""
        with pytest.raises(RuntimeError, match="disappeared"):
            get_cpu_temperature(str(tmp_path / "nonexistent"))

    def test_invalid_content_raises(self, tmp_path):
        """Non-integer content should raise RuntimeError."""
        temp_file = tmp_path / "temp1_input"
        temp_file.write_text("not_a_number\n")
        with pytest.raises(RuntimeError, match="Invalid temperature"):
            get_cpu_temperature(str(temp_file))


class TestGetSensorName:
    """Test sensor name reading."""

    def test_read_sensor_name(self, tmp_path):
        """Read a sensor driver name from the 'name' file."""
        name_file = tmp_path / "name"
        name_file.write_text("k10temp\n")
        temp_file = tmp_path / "temp1_input"
        assert get_sensor_name(str(temp_file)) == "k10temp"

    def test_missing_name_file(self, tmp_path):
        """Missing name file should return 'unknown'."""
        temp_file = tmp_path / "temp1_input"
        assert get_sensor_name(str(temp_file)) == "unknown"


class TestFindCpuSensor:
    """Test dynamic hwmon sensor discovery.

    These tests mock the /sys/class/hwmon/ directory structure.
    """

    def _create_hwmon(self, base_dir, name, temp_value="45000"):
        """Helper: create a fake hwmon directory with name and temp files."""
        hwmon_dir = base_dir / name
        hwmon_dir.mkdir(parents=True, exist_ok=True)
        (hwmon_dir / "name").write_text(f"{name.split('_')[-1] if '_' in name else name}\n")
        (hwmon_dir / "temp1_input").write_text(f"{temp_value}\n")
        return hwmon_dir

    def _create_named_hwmon(self, base_dir, dirname, driver_name, temp_value="45000"):
        """Helper: create a fake hwmon with a specific driver name."""
        hwmon_dir = base_dir / dirname
        hwmon_dir.mkdir(parents=True, exist_ok=True)
        (hwmon_dir / "name").write_text(f"{driver_name}\n")
        (hwmon_dir / "temp1_input").write_text(f"{temp_value}\n")
        return hwmon_dir

    def test_finds_k10temp(self, tmp_path, monkeypatch):
        """Should find k10temp sensor."""
        self._create_named_hwmon(tmp_path, "hwmon0", "acpitz")
        self._create_named_hwmon(tmp_path, "hwmon1", "k10temp")

        monkeypatch.setattr("redragon_temp.temperature.HWMON_BASE", str(tmp_path))
        result = find_cpu_sensor()
        assert result == str(tmp_path / "hwmon1" / "temp1_input")

    def test_finds_coretemp(self, tmp_path, monkeypatch):
        """Should find coretemp sensor."""
        self._create_named_hwmon(tmp_path, "hwmon0", "acpitz")
        self._create_named_hwmon(tmp_path, "hwmon1", "coretemp")

        monkeypatch.setattr("redragon_temp.temperature.HWMON_BASE", str(tmp_path))
        result = find_cpu_sensor()
        assert result == str(tmp_path / "hwmon1" / "temp1_input")

    def test_prefers_k10temp_over_coretemp(self, tmp_path, monkeypatch):
        """k10temp has higher priority than coretemp."""
        self._create_named_hwmon(tmp_path, "hwmon0", "coretemp")
        self._create_named_hwmon(tmp_path, "hwmon1", "k10temp")

        monkeypatch.setattr("redragon_temp.temperature.HWMON_BASE", str(tmp_path))
        result = find_cpu_sensor()
        assert "hwmon1" in result  # k10temp is preferred

    def test_fallback_to_any_sensor(self, tmp_path, monkeypatch):
        """Falls back to any sensor with temp1_input if no known driver."""
        hwmon_dir = tmp_path / "hwmon0"
        hwmon_dir.mkdir()
        (hwmon_dir / "name").write_text("some_unknown_sensor\n")
        (hwmon_dir / "temp1_input").write_text("50000\n")

        monkeypatch.setattr("redragon_temp.temperature.HWMON_BASE", str(tmp_path))
        result = find_cpu_sensor()
        assert result == str(hwmon_dir / "temp1_input")

    def test_no_sensor_raises(self, tmp_path, monkeypatch):
        """Should raise RuntimeError if no sensor is found."""
        # Empty hwmon directory
        monkeypatch.setattr("redragon_temp.temperature.HWMON_BASE", str(tmp_path))
        with pytest.raises(RuntimeError, match="No CPU temperature sensor"):
            find_cpu_sensor()

    def test_missing_hwmon_dir_raises(self, tmp_path, monkeypatch):
        """Should raise RuntimeError if /sys/class/hwmon doesn't exist."""
        monkeypatch.setattr(
            "redragon_temp.temperature.HWMON_BASE",
            str(tmp_path / "nonexistent"),
        )
        with pytest.raises(RuntimeError, match="hwmon directory not found"):
            find_cpu_sensor()


class TestKnownSensors:
    """Test the known sensor list itself."""

    def test_known_sensors_not_empty(self):
        assert len(KNOWN_CPU_SENSORS) >= 1

    def test_k10temp_in_list(self):
        assert "k10temp" in KNOWN_CPU_SENSORS

    def test_coretemp_in_list(self):
        assert "coretemp" in KNOWN_CPU_SENSORS
