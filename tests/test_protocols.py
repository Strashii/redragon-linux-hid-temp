"""Tests for the protocols module."""

import pytest
from redragon_temp.protocols import (
    build_report,
    get_device_info,
    format_id,
    SUPPORTED_DEVICES,
)


class TestBuildReport:
    """Test HID report construction."""

    def test_normal_temperature(self):
        """Report for a normal CPU temperature."""
        report = build_report("redragon_temp_v1", 45)
        assert report == [0x00, 0xAA, 45]

    def test_zero_temperature(self):
        """Report for 0°C."""
        report = build_report("redragon_temp_v1", 0)
        assert report == [0x00, 0xAA, 0]

    def test_max_temperature(self):
        """Report for maximum representable temperature (127)."""
        report = build_report("redragon_temp_v1", 127)
        assert report == [0x00, 0xAA, 127]

    def test_high_temperature_clamped(self):
        """Temperatures above 127 should be clamped."""
        report = build_report("redragon_temp_v1", 200)
        assert report == [0x00, 0xAA, 127]

    def test_negative_temperature_clamped(self):
        """Negative temperatures should be clamped to 0."""
        report = build_report("redragon_temp_v1", -10)
        assert report == [0x00, 0xAA, 0]

    def test_report_id_is_zero(self):
        """First byte should always be Report ID = 0x00."""
        report = build_report("redragon_temp_v1", 50)
        assert report[0] == 0x00

    def test_command_byte_is_aa(self):
        """Second byte should always be command 0xAA."""
        report = build_report("redragon_temp_v1", 50)
        assert report[1] == 0xAA

    def test_report_length(self):
        """Report should always be exactly 3 bytes."""
        report = build_report("redragon_temp_v1", 50)
        assert len(report) == 3

    def test_unknown_protocol_raises(self):
        """Unknown protocol should raise ValueError."""
        with pytest.raises(ValueError, match="Unknown protocol"):
            build_report("nonexistent_protocol", 50)

    def test_various_temperatures(self):
        """Test a range of valid temperatures."""
        for temp in [1, 25, 50, 75, 100, 120]:
            report = build_report("redragon_temp_v1", temp)
            assert report == [0x00, 0xAA, temp]
            assert 0 <= report[2] <= 127


class TestGetDeviceInfo:
    """Test device info lookup."""

    def test_known_device(self):
        """Known VID/PID should return device info."""
        info = get_device_info(0x5131, 0x2007)
        assert info is not None
        assert info["name"] == "Redragon CC-1013"
        assert info["protocol"] == "redragon_temp_v1"

    def test_unknown_device(self):
        """Unknown VID/PID should return None."""
        info = get_device_info(0x0000, 0x0000)
        assert info is None

    def test_partial_match_fails(self):
        """Matching only VID but not PID should return None."""
        info = get_device_info(0x5131, 0x0000)
        assert info is None


class TestFormatId:
    """Test VID/PID formatting."""

    def test_known_device_format(self):
        """Format the known Redragon device."""
        assert format_id(0x5131, 0x2007) == "5131:2007"

    def test_zero_padding(self):
        """Short IDs should be zero-padded to 4 digits."""
        assert format_id(0x01, 0x02) == "0001:0002"

    def test_all_zeros(self):
        assert format_id(0, 0) == "0000:0000"


class TestSupportedDevicesRegistry:
    """Test the device registry itself."""

    def test_registry_not_empty(self):
        """Registry should have at least the original device."""
        assert len(SUPPORTED_DEVICES) >= 1

    def test_redragon_in_registry(self):
        """The original Redragon device must be in the registry."""
        assert (0x5131, 0x2007) in SUPPORTED_DEVICES

    def test_all_entries_have_required_fields(self):
        """Every entry must have 'name' and 'protocol'."""
        for key, info in SUPPORTED_DEVICES.items():
            assert "name" in info, f"Missing 'name' in {key}"
            assert "protocol" in info, f"Missing 'protocol' in {key}"
