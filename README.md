# Redragon Linux HID Temperature Tool

> Your "Chinese card reader" — I mean Redragon cooler — doesn't work on Linux?
> I reverse-engineered mine so you don't have to. 💀

A minimal Linux-first tool to make compatible Redragon LCD coolers actually work without installing Windows.

It reads the CPU temperature from the sysfs hardware monitoring interface (`hwmon`) and sends it directly to the LCD screen over USB HID. No Wine, no bloatware, no setup utility running in the background. Just Linux talking to the hardware.

## Why Linux Support Was Needed

The official configuration software targets Windows and does not provide a native Linux interface for this hardware. 

Rather than running proprietary software through Wine or dealing with heavy VM setups, this project communicates directly with the USB HID interface exposed by the cooler. The result is a lightweight Linux-native solution with no background Windows utilities required.

---

## Features

- Updates the LCD screen with the CPU temperature automatically.
- Works natively as a user-level background service.
- No root required (uses a simple udev rule).
- Dynamic sensor discovery (looks for k10temp, coretemp, zenpower, or whatever is active).
- Includes command-line options for debugging, listings, and one-shot runs.
- Extensible code structure to easily add new devices or protocols.

---

## Hardware Reference — Redragon CC-1013

<p align="center">
  <img src="docs/images/cc1013-overview-rgb.jpg" width="320" alt="Redragon CC-1013 — Overview with RGB fan and LCD display showing 38°C">
  <img src="docs/images/cc1013-lcd-display.jpg" width="200" alt="Redragon CC-1013 — LCD display close-up showing temperature">
  <img src="docs/images/cc1013-side-view.jpg" width="320" alt="Redragon CC-1013 — Side view showing heatsink and RGB fan">
</p>

The **Redragon CC-1013** is a tower-style CPU air cooler with:
- An RGB fan with the Redragon dragon logo
- A small **LCD display on top** that shows CPU temperature in °C
- A USB HID interface (`5131:2007`) that accepts temperature data from the host

The LCD display is the target of this tool — we send the CPU temperature via HID so it displays correctly under Linux without needing the Windows Redragon software.

---

## Tested Hardware

| Device | VID | PID | Status |
|--------|----:|----:|--------|
| Redragon CC-1013 | `0x5131` | `0x2007` | ✅ Tested |

On Linux, the device may appear as:

```
MSR MSR-101U Mini HID magnetic card reader
```

Yes.

That's the "card reader".

It's the cooler.

Don't ask. 💀

> **Note:** This project was developed and tested with a **Redragon CC-1013** cooler that exposes an LCD display through a USB HID interface. Other models may use a different protocol and may not work automatically.
>
> If your cooler looks like the images above, there's a good chance it uses the same protocol. Coolers with different branding but suspiciously similar hardware may also work — if it shows up as a "card reader" in `lsusb`, you might be in the right place.

**Have a working device?** Open an issue or PR to add it to the list:

```
Model:
VID:
PID:
Linux distro:
lsusb description:
Works: Yes/No
Notes:
```

---

## How It Works

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐     ┌─────────────┐
│ Linux hwmon  │────▶│  Read temp   │────▶│ Build HID    │────▶│  Redragon   │
│ (k10temp,    │     │  from sysfs  │     │ report       │     │  LCD screen │
│  coretemp)   │     │              │     │ [00 AA temp] │     │             │
└─────────────┘     └──────────────┘     └──────────────┘     └─────────────┘
                                                                    USB HID
```

The tool reads the CPU temperature from `/sys/class/hwmon/` and sends it to the cooler's LCD via a simple 3-byte USB HID report. It dynamically detects the correct temperature sensor (`k10temp`, `coretemp`, `zenpower`, or any available `hwmon` device).

---

## Quick Start

```bash
# Clone the repository
git clone https://github.com/rileystrauss/redragon-linux-hid-temp.git
cd redragon-linux-hid-temp

# Run the installer
chmod +x install.sh
./install.sh

# Enable the background service
systemctl --user enable --now redragon-temp.service

# Check it's working
systemctl --user status redragon-temp.service
```

That's it. Your CPU temperature should now appear on the Redragon LCD.

```
Install → Connect Redragon cooler → Enable service → CPU temperature appears on LCD → Done.
```

---

## Installation (Manual)

### Prerequisites

- **Python 3.6+**
- **hidapi** system library
- **Python `hid` module**

Install the system library for your distro:

```bash
# Arch Linux / Garuda / Manjaro
sudo pacman -S hidapi

# Ubuntu / Debian
sudo apt install libhidapi-hidraw0 libhidapi-dev

# Fedora
sudo dnf install hidapi

# openSUSE
sudo zypper install hidapi
```

Install the Python module:

```bash
pip install --user hid
```

### Install the Tool

```bash
# Copy the script
mkdir -p ~/.local/bin
cp -r src/redragon_temp ~/.local/bin/.redragon-temp-src/

# Create the launcher (install.sh does this automatically)
# See install.sh for the launcher script content

# Make sure ~/.local/bin is in your PATH
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
```

---

## udev Setup

The tool needs permission to access the USB HID device without root.

### Install the udev rule

```bash
sudo cp udev/99-redragon-cooler.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger
```

### What the rule does

```
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="5131", ATTRS{idProduct}=="2007", MODE="0666", TAG+="uaccess"
```

- `MODE="0666"` — allows read/write access for all users (only for this specific device)
- `TAG+="uaccess"` — allows the user with the active login session to control the device natively

Both are needed. On Garuda/Arch, `TAG+="uaccess"` alone may not be sufficient — `MODE="0666"` ensures the device node is accessible even before the login session is fully initialized.

### Verify permissions

After installing the rule and replugging the device:

```bash
ls -l /dev/hidraw*
```

You should see the Redragon device with open permissions. If not, unplug and replug the cooler.

### Alternative: Group-based permissions

If you prefer not to use `MODE="0666"`, you can use group-based access:

```
SUBSYSTEM=="hidraw", ATTRS{idVendor}=="5131", ATTRS{idProduct}=="2007", GROUP="plugdev", MODE="0660", TAG+="uaccess"
```

Then add your user to the group:

```bash
sudo usermod -aG plugdev $USER
# Log out and back in for the group change to take effect
```

---

## systemd Service

The tool runs as a user-level systemd service — no root needed.

### Enable and start

```bash
systemctl --user enable --now redragon-temp.service
```

### Check status

```bash
systemctl --user status redragon-temp.service
```

### View logs

```bash
journalctl --user -u redragon-temp.service -f
```

### Restart after changes

```bash
systemctl --user restart redragon-temp.service
```

### Stop and disable

```bash
systemctl --user disable --now redragon-temp.service
```

---

## CLI Usage

```bash
redragon-temp                  # Main loop: send temp every 2 seconds
redragon-temp --once           # Send temperature once and exit
redragon-temp --device         # Show detected compatible devices
redragon-temp --debug          # Verbose mode with full HID/sensor details
redragon-temp --debug --once   # Debug info for a single send
redragon-temp --interval 5     # Update every 5 seconds instead of 2
redragon-temp --version        # Show version
```

### Example: Debug output

```
$ redragon-temp --debug --once
CPU sensor:  k10temp
Sensor path: /sys/class/hwmon/hwmon3/temp1_input

Device:      Redragon CC-1013
VID/PID:     5131:2007
HID path:    b'/dev/hidraw2'
Protocol:    redragon_temp_v1

  Temp: 42°C  →  Report: [0x00, 0xAA, 0x2A]
```

---

## Troubleshooting

### "Device not found"

- Check the cooler is connected: `lsusb | grep 5131`
- Remember: it may show up as `MSR MSR-101U Mini HID magnetic card reader` 💀
- Make sure the device is supported (check VID/PID)

### "Permission denied opening HID device" / "open failed"

This is the most common issue after a fresh install or kernel update.

1. **Install the udev rule** (see [udev Setup](#udev-setup) above)
2. **Reload rules:** `sudo udevadm control --reload-rules && sudo udevadm trigger`
3. **Unplug and replug** the cooler
4. **Verify:** `ls -l /dev/hidraw*`

### "No CPU temperature sensor found"

- Check if hwmon is available: `ls /sys/class/hwmon/*/name`
- The tool looks for `k10temp` (AMD), `coretemp` (Intel), or `zenpower`
- If your sensor has a different driver name, the tool will fall back to any available sensor with a `temp1_input` file

### Service keeps restarting

- Check logs: `journalctl --user -u redragon-temp.service -f`
- The service auto-restarts on failure (e.g., USB disconnect). This is normal.
- If it restart-loops, the device may not be connected or permissions are wrong.

---

## Finding Your VID/PID

If you have a different Redragon cooler model (or a suspiciously similar Chinese cooler):

```bash
# List all USB devices
lsusb

# Look for something like:
# Bus 001 Device 005: ID 5131:2007 MSR MSR-101U Mini HID magnetic card reader
#                                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
#                                   Yes, really. It's the cooler.

# For more detail:
lsusb -v -d 5131: 2>/dev/null | head -30
```

The `ID` field shows `VID:PID`. If your device has a different PID, it may need a different protocol.

---

## Adding a New Device

1. Find your VID/PID using `lsusb`
2. Edit `src/redragon_temp/protocols.py`
3. Add an entry to `SUPPORTED_DEVICES`:

```python
SUPPORTED_DEVICES = {
    (0x5131, 0x2007): {
        "name": "Redragon CC-1013",
        "protocol": "redragon_temp_v1",
    },
    # Add your device here:
    (0xVVVV, 0xPPPP): {
        "name": "Your Device Name",
        "protocol": "redragon_temp_v1",  # try this first
    },
}
```

4. Test with `redragon-temp --debug --once`
5. If the same protocol doesn't work, you may need to capture USB traffic to discover the correct report format
6. Open a PR with your findings!

---

## Reverse Engineering Notes

### The "Card Reader" Mystery

When you plug the Redragon CC-1013 into a Linux machine and run `lsusb`, you don't see "Redragon Cooler". You see:

```
MSR MSR-101U Mini HID magnetic card reader
```

That's because the USB controller chip inside the cooler (`VID 0x5131`) was originally designed for magnetic card readers. Redragon (or their OEM) repurposed the chip to drive the LCD display. The VID belongs to the chip manufacturer, not Redragon, and the default USB descriptor was never changed.

This is completely normal for Chinese OEM hardware — the same chip ends up in dozens of unrelated products. The important thing is that the HID interface works, and we can talk to the LCD through it.

### HID Protocol

The HID protocol for the device (`5131:2007`) was discovered through USB traffic analysis. The device accepts a simple 3-byte HID report:

| Byte | Value | Purpose |
|------|-------|---------|
| 0 | `0x00` | Report ID |
| 1 | `0xAA` | Temperature display command |
| 2 | `0x00`–`0x7F` | Temperature in °C |

The official software periodically refreshes the display. This tool sends updates every 2 seconds to keep the display synchronized and active. If communication stops, the display will retain the last sent value.

### Why This Matters

Other Redragon models with LCD screens — or completely different brands with suspiciously similar hardware — may use the same protocol with a different VID/PID. If you find one that works, please report it! You're contributing to a small but real piece of Linux hardware documentation.

---

## Uninstalling

```bash
chmod +x uninstall.sh
./uninstall.sh
```

This will:
- Stop and disable the systemd service
- Remove the installed script
- Remove the udev rule (requires sudo)
- Reload udev rules

---

## Project Philosophy

This project follows a simple principle: **do one thing, do it well.**

- No GUI — this is a background service
- No configuration files — CLI flags are enough
- No bloated dependencies — just Python + hidapi
- No AppImage — this integrates with your system natively
- Small enough to read the entire codebase and understand what's happening

---

## License

MIT License — see [LICENSE](LICENSE)

---

## Disclaimer

This is an unofficial, community-driven project. It is not affiliated with, endorsed by, or connected to Redragon or any hardware manufacturer. Use at your own risk.

The tool sends data to a USB HID device. While the protocol has been tested and appears safe, incorrect modifications could theoretically send unexpected data to your hardware. The author is not responsible for any damage.
