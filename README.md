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

## Project structure

```
index.html      the whole app (HTML, CSS and JavaScript)
assets/         logo (SVG) and PNG icons
install.sh      installs the desktop launcher on Ubuntu
uninstall.sh    removes it
```

## Data

Tasks and the selected theme are saved in the browser's local storage. They stay on your machine and don't sync between browsers or devices. The installed app keeps its own separate storage.
