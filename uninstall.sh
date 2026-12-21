#!/usr/bin/env bash
# Removes TaskHub and its saved window data. Your tasks file (~/.config/taskhub/tasks.json) is kept.
rm -rf "$HOME/.local/share/taskhub" "$HOME/.local/bin/taskhub" "$HOME/.local/share/applications/taskhub.desktop"
find "$HOME/.local/share/icons/hicolor" -name 'taskhub.*' -delete 2>/dev/null
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo "TaskHub removed."
