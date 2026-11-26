#!/bin/sh
# Автозапуск сервера на macOS: стартует при входе в систему и перезапускается при сбое.
# Установить: sh scripts/install_autostart_macos.sh      Убрать: sh scripts/install_autostart_macos.sh remove
# Сервер слушает только 127.0.0.1 (доступен лишь с этого компьютера): http://127.0.0.1:8000
set -e
PROJECT="$(cd "$(dirname "$0")/.." && pwd)"
LABEL="com.conceptmap.server"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
DOMAIN="gui/$(id -u)"

launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
if [ "$1" = "remove" ]; then
  rm -f "$PLIST"; echo "Автозапуск удалён."; exit 0
fi

mkdir -p "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
cat > "$PLIST" <<PLISTEOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>$PROJECT/.venv/bin/python</string><string>-m</string><string>uvicorn</string>
    <string>app.main:app</string><string>--host</string><string>127.0.0.1</string><string>--port</string><string>8000</string>
  </array>
  <key>WorkingDirectory</key><string>$PROJECT</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$HOME/Library/Logs/conceptmap.log</string>
  <key>StandardErrorPath</key><string>$HOME/Library/Logs/conceptmap.log</string>
</dict></plist>
PLISTEOF
launchctl bootstrap "$DOMAIN" "$PLIST"
echo "Автозапуск установлен. Адрес: http://127.0.0.1:8000  (лог: ~/Library/Logs/conceptmap.log)"
