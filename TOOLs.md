# BARBIE's tools

The one folder the files tools may see: **`notes/`** (set by `FRIDAY_FOLDER`).

Every **change** tool is marked `ask first`. There are no change tools yet — the calendar is read-only in
this version. If one is added, it must (a) never delete, and (b) ask the user via elicitation before it writes.

| # | Family name | When to use it | Inputs | Returns | Read or change? |
|---|---|---|---|---|---|
| 1 | `calendar_list_events` | To see what's on a given day ("what's on tomorrow?") | `date` (string, required, `YYYY-MM-DD`) | Up to 10 lines `HH:MM Title`; `More: N more events that day` when there are more | **read** |
| 2 | `files_search` | To find files by name, before reading | `query` (string, required), `cursor` (string, optional, from the last `More:` line) | Up to 10 filenames; `More: cursor=N` if there are more | **read** |
| 3 | `files_read` | To read one file's text, after `files_search` returns its name | `path` (string, required, a name from `files_search`) | First 2,000 characters, or a tool error if the path is outside the folder | **read** |

**Not built on purpose:** `calendar_delete_event` — deleting from a calendar is destructive and cannot be undone,
so it is out of scope for a read-only assistant this week.

**Read-only guarantee:** `files.py` has no write, delete, move or rename call. `inside()` returns `None` for any
path that resolves outside `notes/` — including `../secrets.txt`, `/etc/passwd`, and `a/../../b`.