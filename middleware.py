"""Agent middleware: drop exact-duplicate tool calls from a single model reply.

Models can request several tool calls in one reply (parallel tool calls); the lead
relies on that to start all three analysts at once. Smaller models sometimes repeat
an entry, e.g. gpt-4o-mini asking for read_financials({'ticker': 'COST'}) twice.
Nothing in the API or LangChain removes the repeat, so both would run. This
middleware keeps the first of any calls with the same tool name and arguments,
right as the model replies: before the tools run and before the approval gate, so a
duplicated publish_memo can't ask for approval twice. Calls with different arguments
are untouched, and repeats across separate turns (e.g. re-reading a file after
editing it) still run.
"""

import json
from collections.abc import Callable
from dataclasses import replace

from langchain.agents.middleware import AgentMiddleware, ModelResponse
from langchain_core.messages import AIMessage


def dedupe_tool_calls(tool_calls: list[dict]) -> tuple[list[dict], list[str]]:
    """Return (calls with exact duplicates removed, names of the removed calls)."""
    seen: set[tuple[str, str]] = set()
    unique, removed = [], []
    for call in tool_calls:
        key = (call["name"], json.dumps(call.get("args", {}), sort_keys=True, default=str))
        if key in seen:
            removed.append(call["name"])
        else:
            seen.add(key)
            unique.append(call)
    return unique, removed


def _print_dim(text: str) -> None:
    from rich.console import Console

    Console().print(f"[dim]{text}[/dim]")


class DedupeToolCalls(AgentMiddleware):
    """Removes exact-duplicate tool calls from each model reply.

    Hooks wrap_model_call (not after_model) so the filtered reply is what every
    after_model hook sees, including deepagents' human-in-the-loop gate, which
    otherwise runs first.
    """

    def __init__(self, report: Callable[[str], None] | None = _print_dim) -> None:
        super().__init__()
        self.report = report

    def _filter(self, response: ModelResponse) -> ModelResponse:
        result = []
        for message in response.result:
            if isinstance(message, AIMessage) and len(message.tool_calls) > 1:
                unique, removed = dedupe_tool_calls(message.tool_calls)
                if removed:
                    if self.report:
                        self.report(f"skipped duplicate tool call(s) in one reply: {', '.join(removed)}")
                    message = message.model_copy(update={"tool_calls": unique})
            result.append(message)
        return replace(response, result=result)

    def wrap_model_call(self, request, handler):
        return self._filter(handler(request))

    async def awrap_model_call(self, request, handler):
        return self._filter(await handler(request))
