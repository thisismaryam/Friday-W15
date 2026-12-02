"""FRIDAY as the host (friday_mcp/client.py): TODOs 6 to 8. The last test starts your real server over stdio."""
import io
import json
from types import SimpleNamespace

from friday_mcp import client


def test_to_model_tools_gives_the_shape_most_free_models_take():
    mcp = [{"name": "files_search", "description": "Find files.", "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}]
    got = client.to_model_tools(mcp)
    assert got == [{"type": "function", "function": {"name": "files_search", "description": "Find files.", "parameters": mcp[0]["inputSchema"]}}], \
        f"TODO 8: each MCP tool becomes type function, with name, description and its inputSchema as parameters. Got {got!r}"


def test_request_skips_other_messages_until_its_own_id():
    pretend = SimpleNamespace(stdin=io.StringIO(), stdout=io.StringIO(
        json.dumps({"jsonrpc": "2.0", "method": "notifications/message", "params": {}}) + "\n"
        + json.dumps({"jsonrpc": "2.0", "id": 4, "result": {"tools": []}}) + "\n"))
    answer = client.request(pretend, 4, "tools/list")
    sent = pretend.stdin.getvalue()
    assert sent.endswith("\n") and json.loads(sent) == {"jsonrpc": "2.0", "id": 4, "method": "tools/list", "params": {}}, \
        f"TODO 7: send one JSON-RPC request as one line, got {sent!r}"
    assert answer == {"jsonrpc": "2.0", "id": 4, "result": {"tools": []}}, f"TODO 7: skip the notification and return the answer with id 4, got {answer!r}"


def test_friday_lists_and_calls_the_real_server(tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()
    (folder / "history-essay.txt").write_text("The Romans built roads.", encoding="utf-8")
    server = client.start_server({"FRIDAY_FOLDER": str(folder), "FRIDAY_ICS": str(tmp_path / "none.ics")})
    try:
        mcp_tools = client.list_tools(server)
        names = [t["name"] for t in mcp_tools]
        assert "files_search" in names and "files_read" in names, f"tools/list through the pipe gave {names}"
        tools = client.as_tools(server, mcp_tools)
        assert "history-essay.txt" in tools["files_search"](query="history")
        assert "Romans" in tools["files_read"](path="history-essay.txt")
        assert tools["files_read"](path="../x.txt").startswith("Tool error:"), "a refused path comes back as a tool error FRIDAY can read"
    finally:
        client.stop_server(server)
