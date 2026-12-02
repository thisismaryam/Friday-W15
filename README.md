# FRIDAY, week 15: plugged into my calendar and files

FRIDAY's own MCP server, and FRIDAY's side of the plug.

FRIDAY has three read-only tools: `calendar_list_events` (what's on a given day),
`files_search` (find files by name), and `files_read` (read one file's text).
The files tools see only the `notes/` folder — any path that escapes it is refused.
There are no change tools yet; if one is added, it must ask first via elicitation
and never delete.

## What is in this project

- `friday_mcp/server.py`: the MCP server, over **stdio**, in plain JSON-RPC 2.0 with Python's standard library only. No SDK: it wraps `handle()` in a loop that reads one message per line from stdin and writes each answer as one line to stdout. Logs go to stderr.
- `friday_mcp/ics.py`: reads your calendar file (`.ics`).
- `friday_mcp/files.py`: searches and reads files inside one folder, and refuses any path that leaves it.
- `friday_mcp/client.py`: FRIDAY as the host: starts the server, lists its tools, turns them into the tools the model takes, and calls them.
- `friday_mcp/ask.py`: one question through the week 13 loop, with the server's tools and today's date: `python -m friday_mcp.ask "what's on tomorrow?"`.
- `agent.py`, `model.py`, `feed.py`: copied from the week 13 repo. The loop, the model wrapper, and the event printer.
- `data/calendar.ics` and `notes/`: my calendar export and the one folder FRIDAY may see.
- `tests/`: host-style tests, all offline. 17 tests, all green.
- `TOOLS.md`: the three tools, their inputs, outputs, and read-or-change status.
- `docs/first-task.md`: a real conversation where FRIDAY used the tools.
- `diagram.png`: host, server, tools and data, with one request end to end.

## Fill it in
python -m pip install -r requirements.txt
python -m pytest


On a Mac or Linux, type `python3` if `python` is not found.

## Run the server yourself
python -m friday_mcp.server

text

Then type `{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}` and press Enter: one line comes back. Press Ctrl+D (Ctrl+Z then Enter on Windows) to stop it.

Two settings, both optional: `FRIDAY_ICS` (your calendar file, default `data/calendar.ics`) and `FRIDAY_FOLDER` (the one folder FRIDAY sees, default `notes`).

## Plug it into FRIDAY

`friday_mcp/ask.py` starts the server once, lists its tools, and hands them to the model and to `run_agent`:

```python
from friday_mcp import client

server = client.start_server()
mcp_tools = client.list_tools(server)
model_tools = client.to_model_tools(mcp_tools)   # send these with each model request
tools = client.as_tools(server, mcp_tools)       # run_agent(model, tools, ...) runs these
Then set your free model's settings as in week 13 and ask:

text
python -m friday_mcp.ask "what's on tomorrow?"
python -m friday_mcp.ask "find my history notes"
Tell the model today's date in the first message, so it can work out what "tomorrow" is. ask.py does that in task_for(question, today).

Plug it into another MCP app ((optional)
Most MCP apps can start a local server for you: in that app's settings for MCP servers, give it the command python -m friday_mcp.server, started in this folder, and set FRIDAY_ICS and FRIDAY_FOLDER to full paths.

Safety
Files tools only ever see notes/. inside() resolves every path and refuses anything that escapes, including ../secrets.txt, /etc/passwd, and a/../../b.

Nothing in this project deletes, moves, or writes files.

No change tools exist yet. If one is added, it must use elicitation (ask the user) before writing, and never delete.

Tests never need the network. All 17 pass offline.