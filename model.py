"""Done for you: a real free model, in the course shape run_agent reads. You need not change this file.

It speaks the OpenAI-style chat request most free models take (a free tier, or a local runner such as Ollama),
with the same settings as week 2's first call:
    FRIDAY_URL      the chat address, like http://localhost:11434/v1/chat/completions
    FRIDAY_MODEL    a model that can call tools
    FRIDAY_API_KEY  your key (leave it unset for a local runner); never in a file
It sends the tools from tools.SCHEMAS and turns the reply into {"stop_reason", "tool", "input", "id", "text"}, the
way the two-shapes card (deck s4-w13-d1) shows: tool_calls -> tool_use, stop -> end_turn, length -> max_tokens,
content_filter -> refusal. The tests never use it: they use a pretend model, so they need no network and no key.
"""
import json
import os
import urllib.request

STOP = {"tool_calls": "tool_use", "stop": "end_turn", "length": "max_tokens", "content_filter": "refusal"}


def to_openai(messages):
    """The loop's messages, in the shape the chat request wants."""
    out = []
    for m in messages:
        if m["role"] == "assistant" and "tool" in m:
            out.append({"role": "assistant", "content": None, "tool_calls": [
                {"id": m.get("id") or "call_0", "type": "function", "function": {"name": m["tool"], "arguments": json.dumps(m.get("input") or {})}}]})
        elif m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": m.get("id") or "call_0", "content": m["content"]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out


def real_model(schemas, timeout=60):
    """A model function for run_agent: model(messages) -> one reply in the course shape."""
    url, name, key = os.environ["FRIDAY_URL"], os.environ["FRIDAY_MODEL"], os.environ.get("FRIDAY_API_KEY")

    def model(messages):
        body = {"model": name, "messages": to_openai(messages), "tools": schemas}
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = "Bearer " + key
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
        reply = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
        choice = reply["choices"][0]
        message = choice.get("message") or {}
        calls = message.get("tool_calls") or []
        if calls:  # one tool at a time: the loop runs the first, then asks again
            call = calls[0]
            return {"stop_reason": "tool_use", "tool": call["function"]["name"],
                    "input": json.loads(call["function"].get("arguments") or "{}"), "id": call.get("id")}
        return {"stop_reason": STOP.get(choice.get("finish_reason"), "end_turn"), "text": message.get("content") or ""}
    return model
