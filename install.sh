#!/bin/bash
set -e

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}Installing nanochat RSS Tracker systemd service${NC}"

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Ensure we have the server.py file
if [ ! -f "$SCRIPT_DIR/server.py" ]; then
    echo -e "${YELLOW}Error: server.py not found in $SCRIPT_DIR${NC}"
    exit 1
fi

# Create systemd user directory if it doesn't exist
SYSTEMD_DIR="$HOME/.config/systemd/user"
mkdir -p "$SYSTEMD_DIR"

# Create the service file with the correct path
SERVICE_FILE="$SYSTEMD_DIR/nanochat-rss.service"

echo -e "${BLUE}Creating service file at $SERVICE_FILE${NC}"

cat > "$SERVICE_FILE" << EOF
[Unit]
Description=nanochat Leaderboard RSS Tracker
After=network.target

[Service]
Type=simple
WorkingDirectory=$SCRIPT_DIR
ExecStart=/usr/bin/env uv run server.py
Restart=always
RestartSec=10

# Logging
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=default.target
EOF

# Reload systemd to recognize the new service
echo -e "${BLUE}Reloading systemd daemon${NC}"
systemctl --user daemon-reload

# Enable the service to start on login
echo -e "${BLUE}Enabling service to start on login${NC}"
systemctl --user enable nanochat-rss.service

# Start the service now
echo -e "${BLUE}Starting service${NC}"
systemctl --user start nanochat-rss.service

# Show status
echo ""
echo -e "${GREEN}✓ Installation complete!${NC}"
echo ""
echo "Service status:"
systemctl --user status nanochat-rss.service --no-pager

echo ""
echo -e "${GREEN}Useful commands:${NC}"
echo "  Start:   systemctl --user start nanochat-rss"
echo "  Stop:    systemctl --user stop nanochat-rss"
echo "  Restart: systemctl --user restart nanochat-rss"
echo "  Status:  systemctl --user status nanochat-rss"
echo "  Logs:    journalctl --user -u nanochat-rss -f"
echo "  Disable: systemctl --user disable nanochat-rss"
echo ""
echo -e "${GREEN}RSS feed available at: http://localhost:5000/feed.xml${NC}"
