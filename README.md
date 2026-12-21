# TaskHub

A simple, fast to-do app with priorities, deadlines, tags and a calendar view. It's a single HTML file with no build step and no dependencies. Your tasks are stored locally in your browser.

## Features

- **Tasks:** add, edit and delete tasks with a title, priority (Low, Medium, High), deadline and status (To Do, In Progress).
- **Resizable columns:** drag the lines between the column headers to widen or narrow Task, Priority, Deadline and Status. Your widths are remembered.
- **Inline editing:** change a task's priority, deadline and status straight from its row.
- **Tags:** label tasks (e.g. `Work, Urgent`) and filter by one or more tags.
- **Calendar view:** see every deadline on a month grid. Click a day to add a task, or click a task to edit it.
- **Completed section:** collapsed by default. Completed tasks are deleted automatically 30 days after completion (hover the **?** for details).
- **Search, filter and sort:** search with `Ctrl + K`, filter by priority and sort by deadline, priority or name.
- **Themes:** 20 color themes on a paged bar. Scroll the mouse wheel over it, or use the arrows, to see more. Your choice is remembered.

## Run it

Open `index.html` in any modern browser.

## Install on Ubuntu

This installs TaskHub for your user (no `sudo`) as a desktop app with its own icon and window. It uses Chrome, Chromium, Edge or Brave if one is installed.

```bash
./install.sh
```

Then press the Super key and search for **TaskHub**. Run `./install.sh` again to update after changing the code.

To remove it, including its saved tasks:

```bash
./uninstall.sh
```

## Let Claude manage your tasks

When installed with `install.sh`, TaskHub keeps your tasks in a file, `~/.config/taskhub/tasks.json`, and the app stays in sync with it. A small local service (it starts with the app and exits after you close it) handles this. An MCP server lets AI assistants such as Claude read and change the same tasks, and changes appear in the app within a couple of seconds.

Everything stays on your computer. The sync service only listens on `127.0.0.1` and requires a secret token that `install.sh` creates in `~/.config/taskhub/token`.

**Claude Code** (run once):

```bash
claude mcp add --scope user taskhub -- /usr/bin/python3 ~/.local/share/taskhub/taskhub_mcp.py
```

**Claude Desktop:** add this to `claude_desktop_config.json` under `mcpServers`, then restart it:

```json
"taskhub": {
  "command": "/usr/bin/python3",
  "args": ["/home/YOUR_USER/.local/share/taskhub/taskhub_mcp.py"]
}
```

Then you can ask things like "What should I work on today?", "Add a high-priority task to review the paper by Friday, tagged Work" or "Plan my week from my open tasks".

Available tools: `list_tasks`, `add_task`, `update_task`, `complete_task`, `delete_task` and `list_tags`.

## Project structure

```
index.html      the whole app (HTML, CSS and JavaScript)
assets/         logo (SVG) and PNG icons
server/         task file storage, sync service and MCP server (Python, no dependencies)
install.sh      installs the desktop launcher on Ubuntu
uninstall.sh    removes it
```

## Data

Opened directly from the project folder, the app saves tasks in the browser's local storage. The installed app saves them to `~/.config/taskhub/tasks.json` (with a copy in its own browser storage). Nothing leaves your machine. Run `python3 -m unittest server/test_taskhub.py` to test the server code.
