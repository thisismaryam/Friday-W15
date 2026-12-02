"""FRIDAY's question, end to end (friday_mcp/ask.py, TODO 9): your real server over stdio, with a pretend model and a
pretend week 13 loop, so no network and no key. The pretend loop does what a model would: it calls a calendar tool."""
import subprocess
from datetime import date

import pytest

from friday_mcp import ask, client

ICS = "BEGIN:VCALENDAR\nVERSION:2.0\nBEGIN:VEVENT\nDTSTART:20261117T090000\nSUMMARY:Dentist\nEND:VEVENT\nEND:VCALENDAR\n"


@pytest.fixture
def my_week(tmp_path, monkeypatch):
    (tmp_path / "notes").mkdir()
    (tmp_path / "calendar.ics").write_text(ICS, encoding="utf-8")
    monkeypatch.setenv("FRIDAY_ICS", str(tmp_path / "calendar.ics"))
    monkeypatch.setenv("FRIDAY_FOLDER", str(tmp_path / "notes"))


def test_ask_gives_the_servers_tools_to_the_model_and_the_loop(my_week):
    seen = {}

    def make_model(model_tools):
        seen["told"] = [t["function"]["name"] for t in model_tools]
        return "the model"

    def run_agent(model, tools, task, limits, on_event):
        seen.update(model=model, task=task, limits=limits)
        return {"answer": tools["calendar_list_events"](date="2026-11-17"), "stop_reason": "end_turn"}

    try:
        out = ask.ask("what's on tomorrow?", run_agent, make_model, print, today=date(2026, 11, 16))
    except NotImplementedError as e:
        pytest.fail(str(e))
    assert "calendar_list_events" in seen.get("told", []), f"TODO 9: make_model gets client.to_model_tools(...) of the server's tools, got {seen.get('told')!r}"
    assert seen["model"] == "the model", "TODO 9: run_agent gets the model that make_model made"
    assert "2026-11-16" in seen["task"] and "what's on tomorrow?" in seen["task"], f"TODO 9: the task is task_for(question, today), with the date in it, got {seen['task']!r}"
    assert "max_steps" in seen["limits"], "TODO 9: run_agent gets week 13's limits"
    assert "Dentist" in out["answer"], f"TODO 9: the tools run_agent gets are client.as_tools(...), which call your real server; got {out!r}"


def test_the_server_stops_even_when_the_run_fails(my_week, monkeypatch):
    started = []
    real_start = client.start_server
    monkeypatch.setattr(client, "start_server", lambda env=None: started.append(real_start(env)) or started[-1])

    def broken_loop(model, tools, task, limits, on_event):
        raise TimeoutError("the model did not answer")

    try:
        ask.ask("what's on tomorrow?", broken_loop, lambda tools: "the model", print, today=date(2026, 11, 16))
    except NotImplementedError as e:
        pytest.fail(str(e))
    except TimeoutError:
        pass
    assert started, "TODO 9: ask() starts the server with client.start_server()"
    try:
        started[0].wait(timeout=5)
    except subprocess.TimeoutExpired:
        started[0].kill()
        pytest.fail("TODO 9: the server was still running after the run failed. Stop it in finally: client.stop_server(server)")
