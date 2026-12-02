"""FRIDAY answers one question with your MCP server's tools, inside your week 13 loop."""
import sys
from datetime import date

from friday_mcp import client

LIMITS = {"max_steps": 10, "max_seconds": 120}


def task_for(question, today):
    """Done for you. The task says today's date, so "tomorrow" means a real day."""
    return f"Today is {today:%A} {today.isoformat()}. Use the tools when you need them. {question}"


def ask(question, run_agent, make_model, on_event, today=None, limits=LIMITS):
    """Start the server, hand its tools to the model and to run_agent, ask one question, and always stop the server."""
    server = client.start_server()
    try:
        mcp_tools = client.list_tools(server)
        model = make_model(client.to_model_tools(mcp_tools))
        tools = client.as_tools(server, mcp_tools)
        task = task_for(question, today or date.today())
        return run_agent(model, tools, task, limits, on_event)
    finally:
        client.stop_server(server)


def main(argv):
    """Done for you: the words after the command are the question, and week 13's files do the rest."""
    question = " ".join(argv).strip()
    if not question:
        print('Try: python -m friday_mcp.ask "what\'s on tomorrow?"')
        return
    try:
        import feed
        from agent import run_agent
        from model import real_model
    except ImportError as e:
        print(
            f"Copy agent.py, model.py and feed.py from your week 13 repo into this folder first ({e}).")
        return
    result = ask(question, run_agent, real_model, feed.show)
    print(result["answer"]
          or f"No answer: FRIDAY stopped with {result['stop_reason']}.")


if __name__ == "__main__":
    main(sys.argv[1:])
