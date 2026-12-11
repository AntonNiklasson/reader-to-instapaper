#!/bin/sh
# Install a launchd job that runs sync.py every 15 minutes.
# Remove it: launchctl bootout gui/$(id -u)/local.reader-to-instapaper && rm ~/Library/LaunchAgents/local.reader-to-instapaper.plist
set -eu

LABEL="local.reader-to-instapaper"
DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON="$(command -v python3)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
INTERVAL="${INTERVAL:-900}"

[ -f "$DIR/.env" ] || { echo "Create $DIR/.env first (see .env.example)."; exit 1; }

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$PYTHON</string>
    <string>$DIR/sync.py</string>
  </array>
  <key>WorkingDirectory</key><string>$DIR</string>
  <key>StartInterval</key><integer>$INTERVAL</integer>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>$DIR/sync.log</string>
  <key>StandardErrorPath</key><string>$DIR/sync.log</string>
</dict>
</plist>
PLIST

launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Installed $LABEL. Runs every ${INTERVAL}s. Log: $DIR/sync.log"
