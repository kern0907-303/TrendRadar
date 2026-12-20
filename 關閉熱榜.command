#!/bin/zsh
label="gui/$(id -u)/com.erick.trendradar"
if ! launchctl disable "$label"; then
  echo "無法停用熱榜排程"
  exit 1
fi
if launchctl print "$label" >/dev/null 2>&1; then
  launchctl bootout "$label" || { echo "無法卸載熱榜排程"; exit 1; }
fi
echo "熱榜排程已關閉"
