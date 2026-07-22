#!/usr/bin/env bash
# ============================================================================
# Redragon Temperature Tool — Installer
#
# Installs the tool, udev rule, and systemd user service.
# Run: ./install.sh
# ============================================================================

set -euo pipefail

# ---------------------------------------------------------------------------
# Colors
# ---------------------------------------------------------------------------
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
BOLD='\033[1m'
NC='\033[0m' # No Color

info()    { echo -e "${BLUE}[INFO]${NC}  $*"; }
ok()      { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
fail()    { echo -e "${RED}[FAIL]${NC}  $*"; exit 1; }

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_BIN="$HOME/.local/bin"
INSTALL_SCRIPT="$INSTALL_BIN/redragon-temp"
SERVICE_DIR="$HOME/.config/systemd/user"
SERVICE_FILE="$SERVICE_DIR/redragon-temp.service"
UDEV_RULE="/etc/udev/rules.d/99-redragon-cooler.rules"

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
echo ""
echo -e "${BOLD}Redragon Temperature Tool — Installer${NC}"
echo "========================================"
echo ""

# ---------------------------------------------------------------------------
# 1. Check Python 3
# ---------------------------------------------------------------------------
info "Checking Python 3..."
if command -v python3 &>/dev/null; then
    PY_VERSION=$(python3 --version 2>&1)
    ok "Found: $PY_VERSION"
else
    fail "Python 3 is not installed. Install it with your package manager."
fi

# ---------------------------------------------------------------------------
# 2. Check/install system hidapi library
# ---------------------------------------------------------------------------
info "Checking hidapi system library..."

HIDAPI_FOUND=false

# Check for the library file directly
if ldconfig -p 2>/dev/null | grep -q "libhidapi"; then
    HIDAPI_FOUND=true
elif [ -f /usr/lib/libhidapi-hidraw.so ] || [ -f /usr/lib64/libhidapi-hidraw.so ]; then
    HIDAPI_FOUND=true
elif pkg-config --exists hidapi-hidraw 2>/dev/null; then
    HIDAPI_FOUND=true
fi

if $HIDAPI_FOUND; then
    ok "hidapi library found."
else
    warn "hidapi library not found."
    echo ""
    echo "    Install it for your distribution:"
    echo ""

    if command -v pacman &>/dev/null; then
        echo "      sudo pacman -S hidapi"
    elif command -v apt &>/dev/null; then
        echo "      sudo apt install libhidapi-hidraw0 libhidapi-dev"
    elif command -v dnf &>/dev/null; then
        echo "      sudo dnf install hidapi"
    elif command -v zypper &>/dev/null; then
        echo "      sudo zypper install hidapi"
    else
        echo "      Install the 'hidapi' package using your package manager."
    fi

    echo ""
    read -rp "    Continue anyway? [y/N] " response
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# ---------------------------------------------------------------------------
# 3. Check/install Python hid module
# ---------------------------------------------------------------------------
info "Checking Python 'hid' module..."

if python3 -c "import hid" &>/dev/null; then
    ok "Python 'hid' module is available."
else
    warn "Python 'hid' module not found. Installing..."
    if python3 -m pip install --user hid 2>/dev/null; then
        ok "Installed Python 'hid' module."
    else
        fail "Failed to install 'hid' module. Try: pip install --user hid"
    fi
fi

# ---------------------------------------------------------------------------
# 4. Install the script to ~/.local/bin/
# ---------------------------------------------------------------------------
info "Installing script to $INSTALL_BIN..."

mkdir -p "$INSTALL_BIN"

# Create a launcher script that runs the package
cat > "$INSTALL_SCRIPT" << 'LAUNCHER'
#!/usr/bin/env python3
"""Redragon Temperature Tool — launcher script."""
import sys
import os

# Add the source directory to the path
script_dir = os.path.dirname(os.path.realpath(__file__))
src_dir = os.path.join(script_dir, ".redragon-temp-src")
if os.path.isdir(src_dir):
    sys.path.insert(0, src_dir)

from redragon_temp.cli import main
main()
LAUNCHER

chmod +x "$INSTALL_SCRIPT"

# Copy the source package alongside it
SRC_INSTALL="$INSTALL_BIN/.redragon-temp-src"
rm -rf "$SRC_INSTALL"
mkdir -p "$SRC_INSTALL"
cp -r "$SCRIPT_DIR/src/redragon_temp" "$SRC_INSTALL/"

ok "Installed: $INSTALL_SCRIPT"

# Check if ~/.local/bin is in PATH
if [[ ":$PATH:" != *":$INSTALL_BIN:"* ]]; then
    warn "$INSTALL_BIN is not in your PATH."
    echo "    Add this to your shell profile (~/.bashrc, ~/.zshrc, etc.):"
    echo ""
    echo "      export PATH=\"\$HOME/.local/bin:\$PATH\""
    echo ""
fi

# ---------------------------------------------------------------------------
# 5. Install udev rule (requires sudo)
# ---------------------------------------------------------------------------
info "Installing udev rule..."

if [ -f "$UDEV_RULE" ]; then
    ok "udev rule already exists: $UDEV_RULE"
    echo "    To reinstall, remove it first: sudo rm $UDEV_RULE"
else
    echo "    This requires sudo to write to /etc/udev/rules.d/"
    echo ""
    if sudo cp "$SCRIPT_DIR/udev/99-redragon-cooler.rules" "$UDEV_RULE"; then
        ok "Installed udev rule: $UDEV_RULE"
    else
        warn "Failed to install udev rule. Install it manually:"
        echo "    sudo cp $SCRIPT_DIR/udev/99-redragon-cooler.rules $UDEV_RULE"
    fi
fi

# ---------------------------------------------------------------------------
# 6. Reload udev rules
# ---------------------------------------------------------------------------
info "Reloading udev rules..."
if sudo udevadm control --reload-rules 2>/dev/null && sudo udevadm trigger 2>/dev/null; then
    ok "udev rules reloaded."
else
    warn "Could not reload udev rules. Run manually:"
    echo "    sudo udevadm control --reload-rules"
    echo "    sudo udevadm trigger"
fi

# ---------------------------------------------------------------------------
# 7. Install systemd user service
# ---------------------------------------------------------------------------
info "Installing systemd user service..."

mkdir -p "$SERVICE_DIR"
cp "$SCRIPT_DIR/systemd/redragon-temp.service" "$SERVICE_FILE"
ok "Installed: $SERVICE_FILE"

# Reload systemd user daemon
systemctl --user daemon-reload 2>/dev/null || true
ok "systemd user daemon reloaded."

# ---------------------------------------------------------------------------
# Done
# ---------------------------------------------------------------------------
echo ""
echo -e "${BOLD}========================================${NC}"
echo -e "${GREEN}${BOLD}Installation complete!${NC}"
echo -e "${BOLD}========================================${NC}"
echo ""
echo "Next steps:"
echo ""
echo "  1. If the Redragon cooler is connected, unplug and replug it"
echo "     (so the new udev rule takes effect)."
echo ""
echo "  2. Test the tool:"
echo "     redragon-temp --device"
echo "     redragon-temp --debug --once"
echo ""
echo "  3. Enable the background service:"
echo "     systemctl --user enable --now redragon-temp.service"
echo ""
echo "  4. Check status:"
echo "     systemctl --user status redragon-temp.service"
echo ""
echo "  5. View logs:"
echo "     journalctl --user -u redragon-temp.service -f"
echo ""
