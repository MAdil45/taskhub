#!/usr/bin/env bash
# Removes TaskHub (including saved tasks, which live in its own browser profile).
rm -rf "$HOME/.local/share/taskhub" "$HOME/.local/bin/taskhub" "$HOME/.local/share/applications/taskhub.desktop"
find "$HOME/.local/share/icons/hicolor" -name 'taskhub.*' -delete 2>/dev/null
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo "TaskHub removed."
