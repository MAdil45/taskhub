#!/usr/bin/env bash
# Installs TaskHub as a desktop app on Ubuntu (per-user, no sudo needed).
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
APP="$HOME/.local/share/taskhub"
mkdir -p "$APP" "$HOME/.local/bin" "$HOME/.local/share/applications"
cp "$SRC/index.html" "$APP/"
cp -r "$SRC/assets" "$APP/"
cp "$SRC"/server/taskhub_store.py "$SRC"/server/taskhub_server.py "$SRC"/server/taskhub_mcp.py "$APP/"

# Secret that lets the app (and only the app) talk to the local sync service.
CFG="$HOME/.config/taskhub"; mkdir -p "$CFG"
if [ ! -s "$CFG/token" ]; then
  ( umask 077; python3 -c 'import secrets; print(secrets.token_hex(24))' > "$CFG/token" )
fi
TOKEN="$(cat "$CFG/token")"
sed -i "s/__TASKHUB_TOKEN__/$TOKEN/" "$APP/index.html"
chmod 600 "$APP/index.html"
for n in 48 64 128 256 512; do
  d="$HOME/.local/share/icons/hicolor/${n}x${n}/apps"; mkdir -p "$d"
  cp "$SRC/assets/taskhub-$n.png" "$d/taskhub.png"
done
mkdir -p "$HOME/.local/share/icons/hicolor/scalable/apps"
cp "$SRC/assets/taskhub.svg" "$HOME/.local/share/icons/hicolor/scalable/apps/taskhub.svg"

cat > "$HOME/.local/bin/taskhub" <<LAUNCH
#!/usr/bin/env bash
URL="file://$APP/index.html"
PROFILE="$APP/profile"
PY=/usr/bin/python3; [ -x "\$PY" ] || PY=python3
# Start the local sync service if it is not running (it exits by itself after the app closes).
if ! curl -fs -m 1 http://127.0.0.1:47831/api/ping >/dev/null 2>&1; then
  setsid "\$PY" "$APP/taskhub_server.py" >/dev/null 2>&1 &
  for i in 1 2 3 4 5 6 7 8 9 10; do curl -fs -m 1 http://127.0.0.1:47831/api/ping >/dev/null 2>&1 && break; sleep 0.2; done
fi
for b in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge brave-browser; do
  if command -v "\$b" >/dev/null 2>&1; then
    exec "\$b" --app="\$URL" --user-data-dir="\$PROFILE" --window-size=780,590 --class=TaskHub --name=TaskHub --no-first-run --no-default-browser-check
  fi
done
exec xdg-open "\$URL"
LAUNCH
chmod +x "$HOME/.local/bin/taskhub"

cat > "$HOME/.local/share/applications/taskhub.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=TaskHub
Comment=Simple to-do app with priorities, deadlines and a calendar
Exec=$HOME/.local/bin/taskhub
Icon=taskhub
Terminal=false
Categories=Office;ProjectManagement;
StartupWMClass=TaskHub
DESK
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
echo "TaskHub installed. Press the Super key and search for 'TaskHub'."
echo
echo "To let Claude manage your tasks, run this once:"
echo "  claude mcp add --scope user taskhub -- /usr/bin/python3 $APP/taskhub_mcp.py"
echo "(Claude Desktop: see the README for the config snippet.)"
