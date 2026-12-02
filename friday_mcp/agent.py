"""FRIDAY's agent loop: ask the model, run the tool it asks for, send the result back, ask again, and always stop."""
import time


def run_tool(tools, reply):
    """Runs the tool the model asked for and returns its result as text."""
    fn = tools.get(reply["tool"])
    if fn is None:
        raise LookupError("unknown tool: " +
                          str(reply["tool"]) + ". Tools: " + ", ".join(tools))
    return str(fn(**(reply.get("input") or {})))


def run_agent(model, tools, task, limits, on_event):
    """Runs the loop until the model is done or a limit trips."""
    messages = [{"role": "user", "content": task}]
    started = time.monotonic()
    steps = 0

    def end(stop_reason, answer=None):
        seconds = time.monotonic() - started
        on_event({"type": "end", "stop_reason": stop_reason,
                 "steps": steps, "seconds": seconds})
        return {"answer": answer, "stop_reason": stop_reason, "steps": steps, "seconds": seconds}

    while True:
        # Limits checked BEFORE every model call
        if steps >= limits["max_steps"]:
            return end("max_steps")
        if time.monotonic() - started >= limits["max_seconds"]:
            return end("max_seconds")

        reply = model(messages)
        steps += 1

        stop = reply.get("stop_reason")

        if stop == "tool_use":
            name = reply["tool"]
            messages.append({"role": "assistant", "tool": name,
                             "input": reply.get("input") or {}, "id": reply.get("id")})
            on_event({"type": "tool_start", "tool": name})
            try:
                result = run_tool(tools, reply)
            except Exception as e:
                on_event({"type": "tool_error", "tool": name, "error": str(e)})
                messages.append({"role": "tool", "id": reply.get("id"),
                                 "content": "That tool failed: " + str(e)})
                continue
            on_event({"type": "tool_result", "tool": name, "result": result})
            messages.append(
                {"role": "tool", "id": reply.get("id"), "content": result})
            continue

        if stop == "end_turn":
            on_event({"type": "text", "text": reply.get("text") or ""})
            return end("end_turn", reply.get("text"))

        if stop in ("max_tokens", "refusal"):
            return end(stop)

        return end(stop or "end_turn")
