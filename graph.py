"""Print the compiled graph as Mermaid text — no server, no LangGraph Studio.

Building the agent only constructs the graph, it doesn't call the model, so
this doesn't need an API key.

    uv run python graph.py                    # print to stdout
    uv run python graph.py > docs/graph.mmd    # save for later

Paste the output into a fenced ```mermaid block (GitHub renders it natively)
or https://mermaid.live for an image.
"""

from agent import build_agent

if __name__ == "__main__":
    print(build_agent().get_graph().draw_mermaid())
