#!/usr/bin/env bash
# Installs TaskHub as a desktop app on Ubuntu (per-user, no sudo needed).
set -e
SRC="$(cd "$(dirname "$0")" && pwd)"
APP="$HOME/.local/share/taskhub"
mkdir -p "$APP" "$HOME/.local/bin" "$HOME/.local/share/applications"
cp "$SRC/index.html" "$APP/"
cp -r "$SRC/assets" "$APP/"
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
