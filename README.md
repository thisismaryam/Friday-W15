# FRIDAY, week 15: plugged into my calendar and files

FRIDAY's own MCP server, and FRIDAY's side of the plug.

(Rewrite these lines in your own words: which tools FRIDAY has, which folder it may see, and what it must ask before changing.)

## What is in this starter

- `friday_mcp/server.py`: the MCP server, over **stdio**, in plain JSON-RPC 2.0 with Python's standard library only. No SDK: it wraps the `handle()` you built in the lab (`lab-s4v2-mcp-server`) in a loop that reads one message per line from stdin and writes each answer as one line to stdout. Logs go to stderr.
- `friday_mcp/ics.py`: reads your calendar file (`.ics`).
- `friday_mcp/files.py`: searches and reads files inside one folder, and refuses any path that leaves it.
- `friday_mcp/client.py`: FRIDAY as the host: starts the server, lists its tools, turns them into the tools the model takes, and calls them.
- `friday_mcp/ask.py`: one question through your week 13 loop, with the server's tools and today's date: `python -m friday_mcp.ask "what's on tomorrow?"`.
- `data/calendar.ics` and `notes/`: samples. Replace them with your own calendar export and the one folder you choose.
- `tests/`: ready tests. They are red until you fill in the TODOs, and each red test names its TODO and the card that teaches it.

You can use the official MCP Python SDK instead, if you like; the tests here call `handle()` and `serve()`, so they fit this plain version.

## Fill it in

```
python -m pip install -r requirements.txt
python -m pytest
```

On a Mac or Linux, type `python3` if `python` is not found. Fill in TODO 1, run the tests, then TODO 2, and so on.

## Run the server yourself

```
python -m friday_mcp.server
```

Then type `{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}` and press Enter: one line comes back. Press Ctrl+D (Ctrl+Z then Enter on Windows) to stop it.

Two settings, both optional: `FRIDAY_ICS` (your calendar file, default `data/calendar.ics`) and `FRIDAY_FOLDER` (the one folder FRIDAY sees, default `notes`).

## Plug it into FRIDAY

`friday_mcp/ask.py` (TODO 9, deck s4-w15-d1, card into-the-loop) does this for you. Copy `agent.py`, `model.py` and
`feed.py` from your week 13 repo into this folder, set your free model's settings as in week 13, then:

```
python -m friday_mcp.ask "what's on tomorrow?"
```

Inside, it starts the server once, lists its tools, and hands them to the model and to `run_agent`:

```python
from friday_mcp import client

server = client.start_server()
mcp_tools = client.list_tools(server)
model_tools = client.to_model_tools(mcp_tools)   # send these with each model request
tools = client.as_tools(server, mcp_tools)       # run_agent(model, tools, ...) runs these
```

Tell the model today's date in your first message, so it can work out what "tomorrow" is.

## Plug it into another MCP app (optional)

Most MCP apps can start a local server for you: in that app's settings for MCP servers, give it the command `python -m friday_mcp.server`, started in this folder, and set `FRIDAY_ICS` and `FRIDAY_FOLDER` to full paths. Each app's own help page shows where that setting lives.
