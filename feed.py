"""FRIDAY's live feed: every event from the loop becomes one plain line a person can read."""

PLAIN = {"get_calendar": "your calendar",
         "get_todos": "your to-do list", "add_block": "a free slot"}


def line(event):
    """One plain line for one event."""
    kind = event.get("type")
    if kind == "tool_start":
        return f"Checking {PLAIN.get(event['tool'], event['tool'])}..."
    if kind == "tool_result":
        result = str(event.get("result", "")).strip().splitlines()
        first = result[0] if result else ""
        return f"Got it: {first}" if first else "Found it."
    if kind == "tool_error":
        return f"That failed ({event.get('error', 'error')}); FRIDAY will carry on."
    if kind == "text":
        return event.get("text", "")
    if kind == "end":
        return (f"Stopped: {event['stop_reason']} after "
                f"{event['steps']} steps, {event['seconds']:.1f} s")
    return f"Unknown event: {kind}"


def show(event):
    """What run_agent's on_event calls, so each line appears the moment it happens."""
    print(line(event), flush=True)
