#!/bin/zsh
label="gui/$(id -u)/com.erick.trendradar"
plist="$HOME/Library/LaunchAgents/com.erick.trendradar.plist"
if ! launchctl enable "$label"; then
  echo "無法啟用熱榜排程"
  exit 1
fi
if launchctl print "$label" >/dev/null 2>&1; then
  echo "熱榜排程已開啟"
else
  launchctl bootstrap "gui/$(id -u)" "$plist" && echo "熱榜排程已開啟" || { echo "無法載入熱榜排程"; exit 1; }
fi
