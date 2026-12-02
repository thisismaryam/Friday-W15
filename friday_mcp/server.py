"""FRIDAY's MCP server, over stdio: plain JSON-RPC 2.0, one message per line, with the standard library only (no SDK).

A host starts it for you. To start it yourself, from the folder that holds friday_mcp:
    python -m friday_mcp.server            (on a Mac or Linux: python3 -m friday_mcp.server)

Two settings, both optional environment variables:
    FRIDAY_ICS      your calendar file          (default: data/calendar.ics)
    FRIDAY_FOLDER   the one folder FRIDAY sees   (default: notes)
"""
import json
import os
import sys
from pathlib import Path

from friday_mcp import files, ics

CALENDAR = Path(os.environ.get("FRIDAY_ICS", "data/calendar.ics"))
FOLDER = Path(os.environ.get("FRIDAY_FOLDER", "notes"))


# ---------------------------------------------------------------- the tools (see TOOLS.md)

def calendar_list_events(date):
    events = ics.events_on(ics.read_events(
        CALENDAR.read_text(encoding="utf-8")), date)
    if not events:
        return f"Nothing on {date}."
    lines = [ics.clock(e["start"]) + " " + e.get("title", "(no title)")
             for e in events[:files.PAGE]]
    if len(events) > files.PAGE:
        lines.append(f"More: {len(events) - files.PAGE} more events that day.")
    return "\n".join(lines)


def files_search(query, cursor="0"):
    names, next_cursor = files.search(FOLDER, query, int(cursor or 0))
    if not names:
        return f"No file names contain {query!r}. Try a shorter word."
    more = f"\nMore: cursor={next_cursor} (call files_search again with that cursor)" if next_cursor is not None else ""
    return "\n".join(names) + more


def files_read(path):
    full = files.inside(FOLDER, path)
    if full is None:
        raise PermissionError(
            f"{path!r} is outside the allowed folder. Use a name from files_search, like the ones it lists.")
    if not full.is_file():
        raise FileNotFoundError(
            f"No file called {path!r} in the allowed folder. Use files_search to find its name.")
    return full.read_text(encoding="utf-8", errors="replace")[:2000]


TOOLS = {
    "calendar_list_events": {
        "description": "List the events on one day of your calendar. Use it for questions like 'what's on tomorrow?'. "
                       "date is the day as YYYY-MM-DD, for example 2026-11-17. Returns one line per event: the time, then the title.",
        "inputSchema": {"type": "object", "properties": {"date": {"type": "string", "description": "The day, as YYYY-MM-DD"}}, "required": ["date"]},
        "fn": calendar_list_events,
    },
    "files_search": {
        "description": "Find files in your notes folder whose name contains a word, ten at a time. Use it before files_read. "
                       "query is part of the name, like history. When there are more, the answer ends with More: cursor=N; "
                       "call again with that cursor for the next ten.",
        "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}, "cursor": {"type": "string", "description": "From the last answer's More: line"}}, "required": ["query"]},
        "fn": files_search,
    },
    "files_read": {
        "description": "Read the text of one file in your notes folder (the first 2,000 characters). path is a name from files_search, like history.txt. Only reads, never changes anything.",
        "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
        "fn": files_read,
    },
}


# ---------------------------------------------------------------- one message in, one answer out

def ok(id, result):
    return {"jsonrpc": "2.0", "id": id, "result": result}


def fail(id, code, message):
    return {"jsonrpc": "2.0", "id": id, "error": {"code": code, "message": message}}


def text(t):
    return {"type": "text", "text": t}


def call_tool(params):
    """Run tools/call. Returns a result dict, or raises LookupError for an unknown tool."""
    name = params.get("name")
    tool = TOOLS.get(name)
    if tool is None:
        raise LookupError(name)
    args = params.get("arguments") or {}
    missing = [k for k in tool["inputSchema"].get(
        "required", []) if k not in args]
    if missing:
        return {"content": [text(f"Missing input: {missing[0]}. Call {name} again with it.")], "isError": True}
    try:
        out = tool["fn"](**args)
    except Exception as e:
        return {"content": [text(f"{name} failed: {type(e).__name__}: {e}")], "isError": True}
    if isinstance(out, dict):
        return {"content": [text(json.dumps(out))], "structuredContent": out, "isError": False}
    return {"content": [text(out)], "isError": False}


def handle(raw):
    try:
        msg = json.loads(raw)
    except (ValueError, TypeError):
        return fail(None, -32700, "Parse error")
    if not isinstance(msg, dict):
        return fail(None, -32600, "Invalid Request")
    is_notification = "id" not in msg
    id = msg.get("id")
    if msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return None if is_notification else fail(id, -32600, "Invalid Request")
    if is_notification:
        return None
    method, params = msg["method"], msg.get("params") or {}
    if method == "initialize":
        return ok(id, {
            "protocolVersion": params.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "friday", "version": "0.1.0"},
        })
    if method == "tools/list":
        return ok(id, {"tools": [{"name": n, "description": t["description"], "inputSchema": t["inputSchema"]} for n, t in TOOLS.items()]})
    if method == "tools/call":
        if not isinstance(params, dict) or not isinstance(params.get("name"), str):
            return fail(id, -32602, "Invalid params: tools/call needs a tool name")
        try:
            return ok(id, call_tool(params))
        except LookupError:
            return fail(id, -32602, f"Unknown tool: {params['name']}. Tools: {', '.join(TOOLS)}")
    return fail(id, -32601, f"Method not found: {method}")


# ---------------------------------------------------------------- the pipe

def serve(stdin, stdout, stderr):
    """Read one message per line from stdin, write each answer as one line to stdout, log only to stderr."""
    print("FRIDAY's MCP server is ready", file=stderr, flush=True)
    for line in stdin:
        if not line.strip():
            continue
        answer = handle(line)
        if answer is not None:
            stdout.write(json.dumps(answer) + "\n")
            stdout.flush()


if __name__ == "__main__":
    serve(sys.stdin, sys.stdout, sys.stderr)
