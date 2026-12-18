# tandemwarrior

Personal configuration and toolset for [Taskwarrior](https://taskwarrior.org/) and [Timewarrior](https://timewarrior.net/): configs, hooks, scripts, and shell utilities.

> This is a personal setup, not a framework. It reflects an opinionated workflow and may require adaptation to your own environment.

---

## Overview

`tandemwarrior` ties together Taskwarrior and Timewarrior into a cohesive daily workflow:

- **Unified task/time tracking** — starting or stopping a task in Taskwarrior automatically triggers Timewarrior, with context and task tags propagated automatically.
- **Eisenhower matrix** — a rich terminal view of tasks organized by priority and urgency.
- **Quality control** — interactive review of tasks lacking priority, due date, or other required attributes.
- **Timewarrior reports** — visual timeline, ICS export, and summary with Pomodoro and schedule adjustment options.
- **Multi-machine sync** — Timewarrior data is synchronized across machines via Git (or any file-sync service on mobile).
- **Planning view** — HTML planner generated from task data, displayed in the browser.

---

## Prerequisites

- **[Taskwarrior](https://taskwarrior.org/)** ≥ 3.x
- **[Timewarrior](https://timewarrior.net/)** ≥ 1.9
- **Python 3** with the following packages:
  ```bash
  pip install rich isodate python-dateutil icalendar
  ```
- **tmux** — optional, used by `start.sh` and several scripts
- **jq** — used by `tren` in `task_functions.sh`
- **[Taskwarrior Nautical](https://github.com/catanadj/taskwarrior-nautical)** — optional, for `config-nautical.toml`

---

## Installation

```bash
git clone https://github.com/gynl/tandemwarrior.git ~/tasking
```

> The paths below and `win/tasksync.vbs` assume the repository lives in `~/tasking`. If you clone it elsewhere, adjust them.

### 1. Configuration symlinks

```bash
ln -sf ~/tasking/configs/taskrc ~/.taskrc
ln -sf ~/tasking/configs/config-nautical.toml ~/config-nautical.toml
ln -sf ~/tasking/shell/start.sh ~/start.sh
```

> ⚠️ `taskrc` includes `~/.taskrc_credentials` for sync credentials (e.g. Taskserver). Create that file separately — it must **not** be committed to version control.

### 2. Taskwarrior hooks

```bash
chmod +x ~/tasking/hooks/*.py
for event in on-add on-modify; do
  ln -sf ~/tasking/hooks/on-addORmodify.normalize-priority.py ~/.task/hooks/${event}.normalize-priority.py
  ln -sf ~/tasking/hooks/on-addORmodify.est-to-duration.py    ~/.task/hooks/${event}.est-to-duration.py
done
```

### 3. Shell integration

Add the following to your `~/.bashrc` or `~/.zshrc`:

```bash
export PATH="$HOME/tasking/scripts:$PATH"
source "$HOME/tasking/shell/aliases"
source "$HOME/tasking/shell/task_functions.sh"
```

### 4. Machine tag (optional)

`TASKW_PC_TAG` is used by some export scripts to identify the source machine:

```bash
export TASKW_PC_TAG="desktop"   # or "laptop", "server", etc.
```

### 5. Timewarrior multi-machine sync (optional)

`taskw` supports multi-machine use: start a task on your desktop, stop it from a phone (Termux), etc.

Each Timewarrior interval is tagged with:
- `..<context>` — active Taskwarrior context at start time (`..home`, `..pro`, etc.)
- `.P.<project>` — Taskwarrior project, if any (`.P.Work.ClientA`)
- `.TW.<uuid8>` — first 8 characters of the Taskwarrior task UUID
- The task description

Timewarrior sorts tags byte by byte, so these prefixes always come out in this order: context, project, task ID, then the description. Scripts identify each tag by its prefix, not by its position. `timew sum .P.Work` only matches that exact project; use `twsum --project Work` to include sub-projects.

Sync `~/.timewarrior` between machines using Git (`twsync`), Syncthing, or a cloud folder. On Android, FolderSync works well. The data directory is lightweight; a 5-minute sync interval is usually sufficient.

---

## Repository structure

```
tandemwarrior/          # cloned as ~/tasking
├── configs/
│   ├── taskrc              # Main Taskwarrior configuration
│   ├── taskrc_mobile       # Lightweight mobile variant (e.g. Termux)
│   └── config-nautical.toml
├── hooks/
│   ├── on-addORmodify.normalize-priority.py   # Normalizes priority casing (h → H, etc.)
│   ├── on-addORmodify.est-to-duration.py      # Converts UDA `est` to ISO 8601 `duration`
│   └── on-exit-lastsync.py                    # Store last taskwarrior last sync datetime for taskfollow
├── scripts/
│   ├── eisenhower      # Eisenhower matrix display (priority × urgency)
│   ├── taskctrl        # Interactive task quality review (priority, due date, etc.)
│   ├── tclock          # Big-digit clock for the tmux session (replaces clock-mode)
│   ├── taskfollow      # Live view of active tasks (Rich + Live)
│   ├── taskw           # task + timew wrapper (synchronized start/stop/done)
│   ├── tplanner        # HTML planner generated from task export
│   ├── tpurge          # Delete and purge tasks in one command
│   ├── tquickreview    # Morning review: overdue scheduled tasks + stale tasks
│   ├── tw2graph        # Timewarrior → colored terminal timeline
│   ├── tw2ics          # Timewarrior → .ics calendar export
│   ├── twlib.py        # Shared library for tw2graph, tw2ics, twsum
│   ├── twsum           # Timewarrior summary with adjusted schedule columns
│   └── twsync          # Git-based Timewarrior sync script
├── shell/
│   ├── aliases             # Taskwarrior/Timewarrior aliases
│   ├── task_functions.sh   # Shell functions (tt, twait, tbef, turg, tren, twreg …)
│   └── start.sh            # Launch a preconfigured tmux session
└── win/
    ├── tasksync.vbs               # VBScript wrapper for silent WSL execution
    └── readme.md
```

---

## Hooks

### `on-addORmodify.normalize-priority.py`

Normalizes the `priority` UDA on every add or modify: `h` → `H`, `m` → `M`, etc. Rejects invalid values with a clear error message. Works transparently with the Taskwarrior hook protocol (handles both `on-add` and `on-modify` modes from a single file via symlinks).

### `on-addORmodify.est-to-duration.py`

Converts the custom UDA `est` into an ISO 8601 `duration` field. Accepts two formats:

- **Integer** (e.g. `est:3`) → multiplied by 15 minutes → `duration:PT45M`
- **Explicit duration** (e.g. `est:2h`, `est:1h30m`, `est:PT90M`) → parsed directly

### `on-exit-lastsync.py`

Store last taskwarrior datetime. It is read by taskfollow for displaying.

---

## Scripts

### `taskw` — unified task/time wrapper

A drop-in replacement for `task` that keeps Timewarrior in sync:

```bash
taskw <id> start    # starts the task in Taskwarrior and Timewarrior
taskw <id> stop     # stops both
taskw <id> done     # stops Timewarrior and marks task done
taskw <id> af       # starts the task in auto-fill mode (tag +af, alias: taf <id>)
taskw track <id> HH:MM - HH:MM   # retroactively track a time range
taskw track <id> @<N>             # retag an existing Timewarrior interval
```

**Auto-fill** (`taskw <id> af`): the task is started and tagged `+af`. While it stays active in Taskwarrior, whenever another task tracked in Timewarrior is ended with `taskw <id> stop` or `taskw <id> done`, the auto-fill task resumes in Timewarrior at the end of that interval (no `timew fill` needed). Only one task carries `+af` at a time; stopping or completing it with `taskw` removes the tag, and `task <id> mod -af` turns it off by hand. Other paused tasks are left alone. `taskfollow` shows a blue ⚓ next to it.

Timewarrior intervals are automatically tagged with the task UUID, description, and active context. If running inside the `tasking` tmux session, the Eisenhower matrix is refreshed automatically.

### `eisenhower` — Eisenhower matrix

Displays pending and waiting tasks in a 2×2 matrix (urgency × priority), built with Rich. Supports filtering options and persists display state across calls.

### `taskctrl` — task quality review

Interactively walks through pending tasks and flags issues: missing context tag, no due/scheduled date, etc. Allows inline corrections without leaving the script.

### `taskfollow` — live task monitor

Real-time display (Rich Live) of currently active tasks, with Timewarrior integration status.

### `tplanner` — HTML planner

Generates an HTML planning view from a `task export` JSON. Supports a custom recurrence engine (`cp:` and `anchor:` UDAs) for recurring task projection. Open in browser with:

```bash
task alive +p export | tplanner -o /tmp/planner.html && xdg-open /tmp/planner.html
```

### `tpurge` — delete + purge

Deletes and permanently purges one or more tasks in a single command:

```bash
tpurge 24,28,b86772e0
```

Handles already-deleted tasks gracefully, and resolves both numeric IDs and UUIDs.

### `tquickreview` — morning review

Two-section interactive review:
1. Tasks with the most overdue `scheduled` date (configurable count)
2. Tasks not modified for the longest time

Offers rescheduling options (tomorrow, +3 days, +1 week, etc.) or deletion.

### `tw2ics` — Timewarrior to ICS

Exports a day's Timewarrior entries to a `.ics` calendar file. Options:

| Option | Description |
|--------|-------------|
| `--date YYYY-MM-DD` | Target date (default: today) |
| `--all` / `-A` | All dates, like Timewarrior's `:all` (tw2graph shows only days with entries) |
| `--pomodoro` / `-p` | Add Pomodoro time bonus to each entry |
| `--adjust` / `-a` | Pack entries back-to-back |
| `--pause HH:MMPTxxM` | Insert a midday break when adjusting |
| `--tags TAG` | Inclusive filter by tag (repeatable, OR logic) |
| `--project PROJECT` / `-P` | Filter on a project and its sub-projects (repeatable, OR logic) |
| `--regex REGEX` / `-r` | Keep entries with a tag matching the regex (case-insensitive, repeatable, OR logic) |

### `tclock` — big-digit clock

Shows the time in large digits (with seconds and the date when the pane is big enough). `start.sh` runs it in pane 3 instead of `tmux clock-mode`, which vanished on any key press or click, and disables keyboard input to that pane (`select-pane -d`). To type in that pane again: `tmux select-pane -e -t tasking:0.3`. Options: `--no-seconds`, `--no-date`.

### `tw2graph` — Timewarrior timeline

Renders a colored terminal timeline of Timewarrior entries for one day or a date range. Shares the same options as `tw2ics`. Tasks with the same `.TW.` identifier share a color across the timeline.

### `twsum` — enriched summary

Displays a Timewarrior summary similar to `timew sum`, with extra columns showing adjusted start/end times. Shares options with `tw2ics`, including `--project` and `--regex`. Example with `--regex`: `twsum --date "2026-01-01 - 2026-01-31" -r '\.P\.dev\.'` lists every development sub-project for January.

### `twsync` — Git-based Timewarrior sync

Commits local Timewarrior data changes and syncs with a remote Git repository (pull with rebase, then push). Conflict branches are saved automatically with a timestamped name.

---

## Shell functions and aliases

### Key aliases

| Alias | Expands to |
|-------|-----------|
| `t` | `taskw` |
| `ta` | `taskw add` |
| `tc` | `task context` |
| `tcp` / `tch` | Switch to `pro` / `home` context |
| `td` | Tasks due or scheduled today + active |
| `tl` | Tasks due or scheduled later |
| `tr` | `taskctrl` (quality review) |
| `tas` | `task sync` |
| `tis` | `twsync` |
| `ts` | `task sync && twsync` |
| `teod` | End-of-day: timesheet + summary + gaps |
| `tics` | Export today's Timewarrior to ICS |
| `ticsp` | Same, filtered to `pro` context with Pomodoro and lunch break |
| `tdayp` | Terminal timeline for today (pro context) |
| `tplanp` / `tplanh` | Open HTML planner for `pro` / `home` context |

### Key shell functions

| Function | Description |
|----------|-------------|
| `tt [args]` | Eisenhower matrix + task summary; refreshes the tmux pane if in session |
| `twait <id> <desc>` | Create a blocker task and make `<id>` depend on it |
| `tbef <id> <desc>` | Create a prerequisite task and add it as a dependency of `<id>` |
| `tblb <id>` | List tasks blocked by `<id>` |
| `tdead <id>` | Mark a task as `+dead`, remove due/scheduled, set priority L |
| `turg <desc>` | Create an urgent task and start it immediately |
| `tren <id> <desc>` | Rename a task in both Taskwarrior and Timewarrior |
| `twreg <plage> <regex>` | Get timew sum report filtered by regex |

---

## Windows / WSL

The `win/` directory contains helpers for running `twsync` automatically under Windows via the Task Scheduler, without opening a terminal window:

- `tasksync.vbs` — VBScript wrapper that calls the sync script silently via WSL

See `win/readme.md` for setup instructions.

---

## License

[MIT](LICENSE)
