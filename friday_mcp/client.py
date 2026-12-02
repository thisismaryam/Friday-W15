"""FRIDAY's side of the plug: FRIDAY is the host."""
import itertools
import json
import os
import subprocess
import sys
from pathlib import Path

# the folder that holds friday_mcp
HERE = Path(__file__).resolve().parent.parent


def start_server(env=None):
    """Start `python -m friday_mcp.server` as a child program, with pipes to its stdin and stdout."""
    return subprocess.Popen(
        [sys.executable, "-m", "friday_mcp.server"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        cwd=HERE,
        env={**os.environ, **(env or {})},
    )


def request(server, id, method, params=None):
    """Send one JSON-RPC request and return the answer that carries the same id."""
    message = {"jsonrpc": "2.0", "id": id,
               "method": method, "params": params or {}}
    server.stdin.write(json.dumps(message) + "\n")
    server.stdin.flush()
    while True:
        line = server.stdout.readline()
        if not line:
            raise RuntimeError("the server stopped; its log above says why")
        try:
            answer = json.loads(line)
        except ValueError:
            continue
        if isinstance(answer, dict) and answer.get("id") == id:
            return answer


def list_tools(server):
    """Done for you: ask once, at the start."""
    answer = request(server, 1, "tools/list")
    if "error" in answer:
        raise RuntimeError(f"tools/list failed: {answer['error']}")
    return answer["result"]["tools"]


def to_model_tools(mcp_tools):
    """Turn MCP tools into the tools list most free models take."""
    return [
        {"type": "function",
         "function": {"name": t["name"], "description": t["description"], "parameters": t["inputSchema"]}}
        for t in mcp_tools
    ]


_ids = itertools.count(2)  # request ids after tools/list's 1


def call_tool(server, name, arguments):
    """Done for you. Run one tool. Returns (text, is_error)."""
    answer = request(server, next(_ids), "tools/call",
                     {"name": name, "arguments": arguments})
    if "error" in answer:
        return f"Error from the server: {answer['error'].get('message')}", True
    result = answer["result"]
    words = "\n".join(c.get("text", "") for c in result.get(
        "content", []) if c.get("type") == "text")
    return words, result.get("isError") is True


def as_tools(server, mcp_tools):
    """Done for you. The tools as run_agent from week 13 runs them: name -> function(**arguments) -> text."""
    def make(name):
        def run(**arguments):
            words, is_error = call_tool(server, name, arguments)
            return ("Tool error: " + words) if is_error else words
        return run
    return {t["name"]: make(t["name"]) for t in mcp_tools}


def stop_server(server):
    """Done for you. Closing its stdin ends the server's loop, so it stops by itself."""
    server.stdin.close()
    server.wait(timeout=5)
