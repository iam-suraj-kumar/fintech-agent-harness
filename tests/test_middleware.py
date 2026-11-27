"""DedupeToolCalls: exact-duplicate tool calls in one model reply run only once."""

from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

from middleware import DedupeToolCalls, dedupe_tool_calls


def test_dedupe_keeps_first_of_identical_calls_and_all_distinct_ones():
    calls = [
        {"name": "read_financials", "args": {"ticker": "COST"}, "id": "1"},
        {"name": "read_financials", "args": {"ticker": "COST"}, "id": "2"},
        {"name": "read_financials", "args": {"ticker": "NVDA"}, "id": "3"},
        {"name": "task", "args": {"subagent_type": "news-analyst", "description": "COST"}, "id": "4"},
    ]
    unique, removed = dedupe_tool_calls(calls)
    assert [c["id"] for c in unique] == ["1", "3", "4"]
    assert removed == ["read_financials"]


def test_argument_order_does_not_matter():
    calls = [{"name": "f", "args": {"a": 1, "b": 2}, "id": "1"}, {"name": "f", "args": {"b": 2, "a": 1}, "id": "2"}]
    assert len(dedupe_tool_calls(calls)[0]) == 1


class _FakeToolModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def test_agent_runs_a_duplicated_tool_call_once():
    runs = []

    @tool
    def read_financials(ticker: str) -> str:
        """Read financials for a ticker."""
        runs.append(ticker)
        return '{"ok": true}'

    duplicate_reply = AIMessage("", tool_calls=[
        {"name": "read_financials", "args": {"ticker": "COST"}, "id": "call_1"},
        {"name": "read_financials", "args": {"ticker": "COST"}, "id": "call_2"},
    ])
    model = _FakeToolModel(messages=iter([duplicate_reply, AIMessage("done")]))
    reports = []
    agent = create_agent(model=model, tools=[read_financials], middleware=[DedupeToolCalls(report=reports.append)])

    result = agent.invoke({"messages": [{"role": "user", "content": "Analyze COST."}]})

    assert runs == ["COST"]  # ran once, not twice
    assert len(reports) == 1 and "read_financials" in reports[0]
    tool_messages = [m for m in result["messages"] if type(m).__name__ == "ToolMessage"]
    assert len(tool_messages) == 1  # every remaining call has exactly one result
