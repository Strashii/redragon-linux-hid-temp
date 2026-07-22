#!/usr/bin/env bash
# ============================================================================
# Redragon Temperature Tool — Uninstaller
#
# Removes the tool, udev rule, and systemd user service.
# Run: ./uninstall.sh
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
NC='\033[0m'

info()    { echo -e "${BLUE}[INFO]${NC}  $*"; }
ok()      { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
INSTALL_BIN="$HOME/.local/bin"
INSTALL_SCRIPT="$INSTALL_BIN/redragon-temp"
SRC_INSTALL="$INSTALL_BIN/.redragon-temp-src"
SERVICE_DIR="$HOME/.config/systemd/user"
SERVICE_FILE="$SERVICE_DIR/redragon-temp.service"
UDEV_RULE="/etc/udev/rules.d/99-redragon-cooler.rules"

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
echo ""
echo -e "${BOLD}Redragon Temperature Tool — Uninstaller${NC}"
echo "=========================================="
echo ""

# ---------------------------------------------------------------------------
# 1. Stop and disable systemd service
# ---------------------------------------------------------------------------
info "Stopping systemd user service..."
if systemctl --user is-active --quiet redragon-temp.service 2>/dev/null; then
    systemctl --user stop redragon-temp.service
    ok "Service stopped."
else
    ok "Service was not running."
fi

if systemctl --user is-enabled --quiet redragon-temp.service 2>/dev/null; then
    systemctl --user disable redragon-temp.service
    ok "Service disabled."
else
    ok "Service was not enabled."
fi

# ---------------------------------------------------------------------------
# 2. Remove systemd service file
# ---------------------------------------------------------------------------
info "Removing systemd service file..."
if [ -f "$SERVICE_FILE" ]; then
    rm -f "$SERVICE_FILE"
    systemctl --user daemon-reload 2>/dev/null || true
    ok "Removed: $SERVICE_FILE"
else
    ok "Service file not found (already removed)."
fi

# ---------------------------------------------------------------------------
# 3. Remove installed script and source
# ---------------------------------------------------------------------------
info "Removing installed script..."
if [ -f "$INSTALL_SCRIPT" ]; then
    rm -f "$INSTALL_SCRIPT"
    ok "Removed: $INSTALL_SCRIPT"
else
    ok "Script not found (already removed)."
fi

if [ -d "$SRC_INSTALL" ]; then
    rm -rf "$SRC_INSTALL"
    ok "Removed: $SRC_INSTALL"
fi

# ---------------------------------------------------------------------------
# 4. Remove udev rule (requires sudo)
# ---------------------------------------------------------------------------
info "Removing udev rule..."
if [ -f "$UDEV_RULE" ]; then
    echo "    This requires sudo to remove from /etc/udev/rules.d/"
    if sudo rm -f "$UDEV_RULE"; then
        ok "Removed: $UDEV_RULE"
        sudo udevadm control --reload-rules 2>/dev/null || true
        sudo udevadm trigger 2>/dev/null || true
        ok "udev rules reloaded."
    else
        warn "Could not remove udev rule. Remove manually:"
        echo "    sudo rm $UDEV_RULE"
    fi
else
    ok "udev rule not found (already removed)."
fi

# ---------------------------------------------------------------------------
# Done
# ---------------------------------------------------------------------------
echo ""
echo -e "${GREEN}${BOLD}Uninstallation complete.${NC}"
echo ""
echo "The Redragon Temperature Tool has been fully removed."
echo "The Python 'hid' package was NOT removed (you may still need it)."
echo ""
