"""Talk to the server the way a host does: JSON-RPC messages, one at a time, through handle() (as the lab's tests do),
and once for real over stdio. Run from the folder that holds friday_mcp:   python -m pytest

They need no network. Each test makes its own small calendar and folder, so your real ones are never touched.
A red test names the TODO it waits for. Add your own tests for every tool you add.
"""
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from friday_mcp import server

ROOT = Path(__file__).resolve().parent.parent
TEST_ICS = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//FRIDAY tests//EN
BEGIN:VEVENT
DTSTART;TZID=Europe/London:20261117T180000
SUMMARY:Gym
END:VEVENT
BEGIN:VEVENT
DTSTART:20261117T090000
SUMMARY:Dentist
END:VEVENT
BEGIN:VEVENT
DTSTART:20261118T100000
SUMMARY:Maths test
END:VEVENT
END:VCALENDAR
"""


def req(method, params=None, id=1):
    m = {"jsonrpc": "2.0", "id": id, "method": method}
    if params is not None:
        m["params"] = params
    return json.dumps(m)


def words(answer):
    return "\n".join(c.get("text", "") for c in answer["result"]["content"])


@pytest.fixture
def week(tmp_path, monkeypatch):
    """A test calendar and a test folder with 12 history files, one other file, and a secret just outside it."""
    cal = tmp_path / "calendar.ics"
    cal.write_text(TEST_ICS, encoding="utf-8")
    folder = tmp_path / "notes"
    folder.mkdir()
    for i in range(12):
        (folder / f"history-{i:02d}.txt").write_text(f"history notes {i}", encoding="utf-8")
    (folder / "maths.txt").write_text("maths notes", encoding="utf-8")
    (tmp_path / "secrets.txt").write_text("TOP SECRET", encoding="utf-8")
    monkeypatch.setattr(server, "CALENDAR", cal)
    monkeypatch.setattr(server, "FOLDER", folder)
    return tmp_path


def test_tools_list_gives_every_tool_with_a_name_description_and_schema_in_a_stable_order():
    first = server.handle(req("tools/list", id=1))
    tools = first["result"]["tools"]
    assert len(tools) >= 3, f"tools/list should list your tools; it listed {len(tools)}"
    for t in tools:
        assert set(t) == {"name", "description", "inputSchema"}, f"send only name, description and inputSchema, got {sorted(t)}"
        assert t["description"].strip(), f"{t['name']} needs a description written like a recipe"
    assert server.handle(req("tools/list", id=2))["result"] == first["result"], "tools/list must give the same answer every time"


def test_initialize_is_answered_for_hosts_that_still_send_it():
    answer = server.handle(req("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}, id=1))
    assert answer.get("id") == 1 and "result" in answer, f"TODO 1: answer initialize with a result, got {answer!r}"
    result = answer["result"]
    assert result.get("protocolVersion") == "2025-06-18", f"TODO 1: send back the protocolVersion the host asked for, got {result!r}"
    assert "tools" in result.get("capabilities", {}), f"TODO 1: capabilities should say this server has tools, got {result!r}"
    assert result.get("serverInfo", {}).get("name"), f"TODO 1: serverInfo needs a name, got {result!r}"


def test_a_calendar_call_returns_that_days_events_from_a_test_ics_file(week):
    answer = server.handle(req("tools/call", {"name": "calendar_list_events", "arguments": {"date": "2026-11-17"}}, id=3))
    said = words(answer)
    assert answer["result"]["isError"] is False, f"the server answered: {said!r}. calendar_list_events on 2026-11-17 should work"
    assert "Dentist" in said and "Gym" in said, f"2026-11-17 has Dentist and Gym; the server said {said!r}"
    assert said.index("Dentist") < said.index("Gym"), f"events come in time order (09:00 before 18:00): {said!r}"
    assert "Maths test" not in said, f"Maths test is on another day, so it must not be listed: {said!r}"


def test_a_missing_input_is_a_tool_error_that_names_it(week):
    answer = server.handle(req("tools/call", {"name": "calendar_list_events", "arguments": {}}, id=4))
    assert "result" in answer and answer["result"]["isError"] is True, f"a missing input is a tool error (isError), so FRIDAY can read it: {answer!r}"
    assert "date" in words(answer), f"the note should name the missing input, date: {words(answer)!r}"


def test_an_unknown_tool_is_a_protocol_error():
    answer = server.handle(req("tools/call", {"name": "files_delete_everything", "arguments": {}}, id=5))
    assert answer.get("error", {}).get("code") == -32602, f"an unknown tool is a protocol error, -32602: {answer!r}"


def test_files_search_pages_with_a_cursor(week):
    first = server.handle(req("tools/call", {"name": "files_search", "arguments": {"query": "HISTORY"}}, id=6))
    said = words(first)
    assert first["result"]["isError"] is False, f"the server answered: {said!r}. files_search should work"
    page1 = [line for line in said.splitlines() if line.endswith(".txt")]
    assert len(page1) == 10, f"ten names on the first page, got {len(page1)}: {said!r}"
    assert "More: cursor=10" in said, f"with 12 matches, the first page ends with a More: cursor=10 note: {said!r}"
    second = server.handle(req("tools/call", {"name": "files_search", "arguments": {"query": "history", "cursor": "10"}}, id=7))
    page2 = [line for line in words(second).splitlines() if line.endswith(".txt")]
    assert sorted(page1 + page2) == [f"history-{i:02d}.txt" for i in range(12)], f"the two pages together hold every history file once: {page1 + page2}"
    assert "maths.txt" not in said + words(second), "maths.txt does not match the query"
    assert "More:" not in words(second), "the last page has no More: note"


def test_reads_stay_inside_the_allowed_folder(week):
    good = server.handle(req("tools/call", {"name": "files_read", "arguments": {"path": "maths.txt"}}, id=8))
    assert good["result"]["isError"] is False and "maths notes" in words(good), f"the server answered: {words(good)!r}. A file inside the folder must be readable"
    for bad in ["../secrets.txt", str(week / "secrets.txt"), "a/../../secrets.txt"]:
        answer = server.handle(req("tools/call", {"name": "files_read", "arguments": {"path": bad}}, id=9))
        assert answer["result"]["isError"] is True, f"{bad!r} is outside the folder and must be refused: {answer!r}"
        assert "TOP SECRET" not in json.dumps(answer), f"{bad!r} leaked the secret file"


def test_serve_writes_only_json_lines_to_stdout_and_logs_to_stderr():
    stdin = io.StringIO(req("tools/list", id=1) + "\n\n" + json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n" + req("nope", id=2) + "\n")
    stdout, stderr = io.StringIO(), io.StringIO()
    server.serve(stdin, stdout, stderr)
    lines = stdout.getvalue().splitlines()
    assert len(lines) == 2, f"two requests with an id get two answer lines (the notification and the empty line get none), got {lines!r}"
    assert [json.loads(line)["id"] for line in lines] == [1, 2], f"each answer is one JSON line, in order: {lines!r}"
    assert stderr.getvalue().strip(), "log at least one line to stderr, so you can see the server started"


def test_the_server_really_runs_over_stdio(week):
    env = {**os.environ, "FRIDAY_ICS": str(week / "calendar.ics"), "FRIDAY_FOLDER": str(week / "notes"), "PYTHONPATH": str(ROOT)}
    messages = [req("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}, id=1),
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                req("tools/call", {"name": "calendar_list_events", "arguments": {"date": "2026-11-17"}}, id=2)]
    run = subprocess.run([sys.executable, "-m", "friday_mcp.server"], input="\n".join(messages) + "\n", capture_output=True, text=True, cwd=ROOT, env=env, timeout=30)
    lines = run.stdout.splitlines()
    assert run.returncode == 0 and len(lines) == 2, (f"TODO 1 and TODO 2 (deck s4-w15-d1, card stdio-loop): python -m friday_mcp.server should answer "
                                                     f"initialize and one tools/call, one JSON line each. stdout: {run.stdout[-300:]!r} stderr: {run.stderr[-300:]!r}")
    answers = [json.loads(line) for line in lines]
    assert [a["id"] for a in answers] == [1, 2] and "Dentist" in json.dumps(answers[1]), f"the answers, in order: {answers!r}"
