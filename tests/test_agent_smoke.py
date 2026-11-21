import os
import re
from pathlib import Path

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from dotenv import load_dotenv

from llm import api_key_var
from paths import REPO_ROOT

load_dotenv(REPO_ROOT / ".env")

pytestmark = pytest.mark.skipif(
    not os.environ.get(api_key_var()),
    reason=f"requires {api_key_var()} for a real LLM call",
)

# Required sections from skills/memo-house-style/SKILL.md, in order.
REQUIRED_SECTIONS = ["Summary", "Business Overview", "Financial Health", "Recent News", "Risks", "Stance"]

# Deliberately narrow, not a blanket ban on "buy"/"sell" — those words show
# up in legitimate financial vocabulary (SG&A/"selling expenses",
# "sell-through rate", "bulk-buying power"). These patterns only match
# actual definitive recommendation phrasing, which the house style forbids.
FORBIDDEN_STANCE_PATTERNS = [
    r"\bstrong buy\b",
    r"\b(buy|sell) rating\b",
    r"\bwe (recommend|suggest) (buying|selling)\b",
    r"\b(buy|sell) the stock\b",
    r"\boutperform\b",
    r"\bunderperform\b",
]


def _assert_valid_memo(content: str) -> None:
    """Automated eval for a published memo: binary section/disclaimer checks
    plus a behavioral check that the house style's "never recommend buy/sell"
    rule actually held, not just that a memo was produced at all."""
    assert "Demo output for illustration only — not investment advice." in content
    for section in REQUIRED_SECTIONS:
        pattern = re.compile(rf"^#{{1,3}}\s*\**{re.escape(section)}\**", re.MULTILINE | re.IGNORECASE)
        assert pattern.search(content), f"memo is missing required section: {section}"
    lowered = content.lower()
    for forbidden in FORBIDDEN_STANCE_PATTERNS:
        assert not re.search(forbidden, lowered), f"memo contains definitive buy/sell language matching {forbidden!r}"


@pytest.mark.parametrize("ticker", ["COST", "NVDA"])
def test_full_run_produces_approved_memo(tmp_path, monkeypatch, ticker):
    # Imported here, not at module level, so collecting this file stays cheap
    # and never depends on the model client when the tests are skipped.
    from agent import build_agent

    monkeypatch.chdir(tmp_path)
    agent = build_agent(checkpointer=MemorySaver())
    config = {"configurable": {"thread_id": f"test-{ticker}"}}

    result = agent.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": f"Research {ticker} and write an investment memo.",
                }
            ]
        },
        config=config,
        version="v2",
    )

    while result.interrupts:
        result = agent.invoke(
            Command(resume={"decisions": [{"type": "approve"}]}),
            config=config,
            version="v2",
        )

    memo_path = tmp_path / "memo" / f"{ticker}.md"
    assert memo_path.exists()
    _assert_valid_memo(memo_path.read_text())


def test_reject_with_feedback_persists_to_memory(tmp_path, monkeypatch):
    from agent import build_agent

    memory_path = Path(__file__).parent.parent / "memory" / "AGENTS.md"
    seeded_content = memory_path.read_text()
    monkeypatch.chdir(tmp_path)

    try:
        agent = build_agent(checkpointer=MemorySaver())
        config = {"configurable": {"thread_id": "test-memory-COST"}}

        result = agent.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": "Research COST and write an investment memo.",
                    }
                ]
            },
            config=config,
            version="v2",
        )
        assert result.interrupts, "expected the publish_memo interrupt to fire"

        result = agent.invoke(
            Command(
                resume={
                    "decisions": [
                        {
                            "type": "reject",
                            "message": (
                                "Always mention regulatory risk explicitly in the "
                                "Risks section from now on."
                            ),
                        }
                    ]
                }
            ),
            config=config,
            version="v2",
        )
        while result.interrupts:
            result = agent.invoke(
                Command(resume={"decisions": [{"type": "approve"}]}),
                config=config,
                version="v2",
            )

        updated_content = memory_path.read_text()
        # The lead is free to insert the new preference anywhere in the file
        # (observed: right after the header, not appended at the end) as
        # long as it's additive — both the seeded lines and the new one
        # must survive.
        assert "Quantify risk in concrete terms" in updated_content
        assert "Never use definitive buy/sell language" in updated_content
        assert len(updated_content) > len(seeded_content)
    finally:
        memory_path.write_text(seeded_content)


def test_interrupt_tools_can_gate_a_second_tool(tmp_path, monkeypatch):
    """--require-approval's general framework: any tool named in
    interrupt_tools pauses for approval, not just publish_memo. Verifies
    save_house_preference — the recommended second candidate, since it's
    the other action with effects that outlast the current run — actually
    triggers its own separate interrupt when gated, instead of the lead
    running it straight through on a reject."""
    from agent import build_agent

    memory_path = Path(__file__).parent.parent / "memory" / "AGENTS.md"
    seeded_content = memory_path.read_text()
    monkeypatch.chdir(tmp_path)

    try:
        agent = build_agent(
            checkpointer=MemorySaver(),
            interrupt_tools=("publish_memo", "save_house_preference"),
        )
        config = {"configurable": {"thread_id": "test-gate-COST"}}

        result = agent.invoke(
            {"messages": [{"role": "user", "content": "Research COST and write an investment memo."}]},
            config=config,
            version="v2",
        )
        assert result.interrupts, "expected the publish_memo interrupt to fire"
        first_request = result.interrupts[0].value["action_requests"][0]
        assert first_request["name"] == "publish_memo"

        result = agent.invoke(
            Command(
                resume={
                    "decisions": [
                        {"type": "reject", "message": "Hedge the stance more explicitly."}
                    ]
                }
            ),
            config=config,
            version="v2",
        )
        assert result.interrupts, "expected a second interrupt for save_house_preference"
        second_request = result.interrupts[0].value["action_requests"][0]
        assert second_request["name"] == "save_house_preference", (
            f"expected save_house_preference to pause for approval since it's in "
            f"interrupt_tools, got {second_request['name']!r} instead"
        )

        while result.interrupts:
            result = agent.invoke(
                Command(resume={"decisions": [{"type": "approve"}]}),
                config=config,
                version="v2",
            )

        memo_path = tmp_path / "memo" / "COST.md"
        assert memo_path.exists()
    finally:
        memory_path.write_text(seeded_content)
