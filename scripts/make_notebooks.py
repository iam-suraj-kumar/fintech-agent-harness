"""Generate the Analyst Desk walkthrough notebooks into <repo>/notebooks/.

    uv run python scripts/make_notebooks.py notebooks

Overwrites the notebooks and clears their outputs. Edit this file, not the .ipynb files.
Diagrams are rendered once with mermaid-cli and cached in notebooks/diagrams/; only a
new or changed diagram needs MMDC set (e.g. MMDC="mmdc -p puppeteer.json").
"""
import base64
import hashlib
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

import nbformat as nbf

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
REPO_URL = "https://github.com/iam-suraj-kumar/fintech-agent-harness.git"
BRANCH = "develop-gemini"

# ----------------------------------------------------------------------------- setup cell
SETUP = '''# ── Settings ────────────────────────────────────────────────────────────
# In Colab these show as dropdowns (the model dropdown also takes typed names).
LLM_PROVIDER = "default"  # @param ["default", "gemini", "openai"]
LLM_MODEL = "default"  # @param ["default", "gemini-3.5-flash", "gemini-3.8-flash", "gpt-4o-mini"] {allow-input: true}
# LLM_PROVIDER: "default" = .env, else gemini. Needs GEMINI_API_KEY or OPENAI_API_KEY
#   (in Colab: add it under the key icon, Secrets).
# LLM_MODEL: "default" = .env, else the provider's default (gemini-3.5-flash / gpt-4o-mini).
#   Gemini busy (503) or out of free quota (429)? Try gemini-3.8-flash.
# After changing these: Runtime > Restart session > Run all.

import os
import sys
import warnings
from pathlib import Path

if "google.colab" in sys.modules:
    # Google Colab: the notebook imports the repo's code (agent.py, tools.py, ...),
    # so clone it and install the pinned packages on first run; later runs pull updates.
    import subprocess

    REPO = Path("/content/fintech-agent-harness")
    if not REPO.exists():
        print("Colab: cloning the repo and installing packages (about a minute)...")
        subprocess.run(["git", "clone", "-q", "-b", "{BRANCH}", "{REPO_URL}", str(REPO)], check=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(REPO / "requirements.txt")], check=True)
        print("Done. If a later cell fails to import, use Runtime > Restart session and run this cell again.")
    else:
        head = lambda: subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout
        before = head()
        pulled = subprocess.run(["git", "-C", str(REPO), "pull", "-q", "--ff-only"], capture_output=True, text=True)
        if pulled.returncode != 0:
            print("Colab: could not update the repo:", pulled.stderr.strip())
        elif head() != before and any(name in sys.modules for name in ("agent", "tools", "llm", "middleware")):
            # Python keeps already-imported modules in memory, so the new code isn't used yet.
            raise SystemExit("Colab: pulled newer code, but this session already imported the old version. "
                             "Use Runtime > Restart session, then Run all.")
    os.chdir(REPO)
    from google.colab import userdata  # keys live under the key icon (Secrets) in the sidebar

    for secret in ("GEMINI_API_KEY", "OPENAI_API_KEY"):
        try:
            os.environ.setdefault(secret, userdata.get(secret))
        except Exception:
            pass  # not added (or notebook access is off): fine unless that provider is chosen

# Run from the repo root: the agent reads data/, skills/ and memory/ and writes memo/ there.
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")
import logging

# LangChain logs "Error in ... callback" before re-raising a guardrail exception
# (e.g. the token budget); the notebook prints the exception itself, as run.py does.
logging.getLogger("langchain_core.callbacks.manager").setLevel(logging.ERROR)

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")
# The settings above win over .env unless left at "default".
if LLM_PROVIDER != "default":
    os.environ["LLM_PROVIDER"] = LLM_PROVIDER
if LLM_MODEL != "default":
    os.environ["LLM_MODEL"] = LLM_MODEL
elif LLM_PROVIDER != "default":
    os.environ.pop("LLM_MODEL", None)  # a .env model may belong to the other provider

from html import escape

from langchain_core.runnables.graph import NodeStyles

GRAPH_STYLES = NodeStyles(
    default="fill:#DCE6FA,stroke:#2459C2,stroke-width:1px,color:#15202E,line-height:1.2",
    first="fill:#2459C2,stroke:#2459C2,color:#FFFFFF",
    last="fill:#2F7A4A,stroke:#2F7A4A,color:#FFFFFF",
)


class _MermaidGraph:
    """Displays Mermaid code as a diagram. JupyterLab and VS Code draw Mermaid themselves;
    Colab doesn't, so there the browser draws it with Mermaid's JavaScript."""

    def __init__(self, source: str):
        self.source = source

    def _repr_mimebundle_(self, include=None, exclude=None):
        if "google.colab" in sys.modules:
            return {"text/html": (
                '<div style="background:#fff;padding:10px;border-radius:6px;display:inline-block">'
                '<pre class="mermaid">' + escape(self.source) + "</pre></div>"
                '<script type="module">'
                'import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.esm.min.mjs";'
                'mermaid.initialize({startOnLoad: false, theme: "default"});'
                'await mermaid.run({querySelector: "pre.mermaid:not([data-processed])"});'
                "</script>"
            )}
        return {"text/markdown": "```mermaid\\n" + self.source + "\\n```"}


def show_graph(app):
    """Draw a compiled LangGraph graph."""
    return _MermaidGraph(app.get_graph().draw_mermaid(node_colors=GRAPH_STYLES))


from llm import api_key_var, llm_model, llm_provider

print(f"LLM: {llm_provider()} / {llm_model()}   ({api_key_var()} set: {'yes' if os.environ.get(api_key_var()) else 'NO'})")
if llm_model().startswith("gemini") != (llm_provider() == "gemini"):
    print(f"  ! model {llm_model()!r} doesn't look like a model for {llm_provider()}: check LLM_MODEL above")'''.replace(
    "{BRANCH}", BRANCH).replace("{REPO_URL}", REPO_URL)

SETUP_NOTE = '''
### Setup
The next cell connects the notebook to the project: it finds the repo (in Colab it clones it first), loads `.env`, and prints which model this run uses and whether its key is set (never the key itself). The two dropdowns at the top switch provider (Gemini or OpenAI) and model.
'''

# ----------------------------------------------------------------------------- helpers
_MERMAID_BLOCK = re.compile(r"```mermaid\n(.*?)```", re.S)
DIAGRAMS = Path(__file__).resolve().parent.parent / "notebooks" / "diagrams"
_used_diagrams: set[str] = set()


def _diagram_png(source: str) -> tuple[str, bytes]:
    """PNG for a Mermaid diagram, cached in notebooks/diagrams/ by content hash."""
    name = hashlib.sha1(source.encode()).hexdigest()[:12] + ".png"
    path = DIAGRAMS / name
    _used_diagrams.add(name)
    if not path.exists():
        if not os.environ.get("MMDC"):
            sys.exit(f"Diagram {name} is new or changed; set MMDC to a mermaid-cli command to render it.")
        DIAGRAMS.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "diagram.mmd"
            src.write_text(source)
            subprocess.run([*shlex.split(os.environ["MMDC"]), "-i", str(src), "-o", str(path),
                            "-b", "white", "-s", "2", "-q"], check=True)
    return name, path.read_bytes()


def md(text):
    # Diagrams are embedded as PNG attachments: Colab and GitHub don't render Mermaid
    # in Markdown, and an attachment shows everywhere with no internet connection.
    attachments = {}

    def to_image(match: re.Match) -> str:
        name, png = _diagram_png(match.group(1))
        attachments[name] = {"image/png": base64.b64encode(png).decode()}
        return f"![diagram](attachment:{name})"

    cell = nbf.v4.new_markdown_cell(_MERMAID_BLOCK.sub(to_image, text.strip()))
    if attachments:
        cell["attachments"] = attachments
    return cell


def code(text):
    return nbf.v4.new_code_cell(text.strip())


def save(name, cells):
    nb = nbf.v4.new_notebook()
    nb.cells = cells
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nb.metadata["language_info"] = {"name": "python"}
    nbf.write(nb, OUT / name)
    print("wrote", OUT / name)


DESK_DIAGRAM = '''```mermaid
flowchart TD
  U["You: Research COST"] --> L["Lead agent<br/>plans with write_todos"]
  L -->|"task()"| F["filings-analyst<br/>read_filing"]
  L -->|"task()"| N["news-analyst<br/>read_news"]
  L -->|"task()"| X["financials-analyst<br/>read_financials · compute_ratios"]
  F --> S["Lead: write findings, read the house-style skill,<br/>draft the memo"]
  N --> S
  X --> S
  S --> P{"publish_memo<br/>needs approval"}
  P -->|"approve"| M["memo/COST.md"]
  P -->|"reject + feedback"| S
```'''

# ============================================================================= 00
save("00_start_here.ipynb", [
    md('''
# 00 · Start here: an AI research desk, built with deepagents

**You'll learn:** what problem the Analyst Desk solves, what data it reads, how one lead agent and three analyst subagents divide the work, what a *skill* and a *memory* file are, and what the compiled agent looks like as a graph.

**Time:** about 10 minutes · **Cost:** free · **Needs:** no API key.

''' + DESK_DIAGRAM + '''

| Part | What it covers | Code |
|---|---|---|
| 1 | Setup | |
| 2 | The problem | |
| 3 | The data and the tools | `tools.py`, `data/snapshots/` |
| 4 | The lead and its three analysts | `agent.py` |
| 5 | Skill and memory: instructions that live in files | `skills/`, `memory/` |
| 6 | The compiled graph | `agent.py: build_agent()` |
| 7 | Recap and next steps | |
'''),
    md('''
---
## Part 1 · Setup
''' + SETUP_NOTE),
    code(SETUP),
    md('''
---
## Part 2 · The problem

Writing an investment research memo means reading a 10-K filing, the recent news and the financial statements, computing a few ratios, and then writing it all up in the house style, with a person signing off before anything is published.

One big prompt does this badly: the context gets huge, the model forgets steps, and nothing stops it publishing on its own. The Analyst Desk splits the job the way a real desk would:

- a **lead agent** that plans the work as a to-do list and delegates,
- three **analyst subagents**, each with one source and its own small context,
- a **skill file** with the house style and a **memory file** with learned preferences,
- an **approval gate**: the memo is only published after a person approves it.

`deepagents` provides all of these out of the box (planning, subagents, a virtual filesystem, skills, memory, human-in-the-loop); this repo configures them in about 200 lines (`agent.py`).
'''),
    md('''
---
## Part 3 · The data and the tools

The desk works from **static snapshots** in `data/snapshots/<TICKER>/` (a 10-K summary, news, and reported financials), so runs are repeatable and need no market-data account. Two tickers are included:
'''),
    code('''
from paths import AVAILABLE_TICKERS, SNAPSHOT_DIR

for ticker in AVAILABLE_TICKERS:
    files = sorted(p.name for p in (SNAPSHOT_DIR / ticker).iterdir())
    print(ticker, "->", files)
'''),
    md('''
The analysts can only reach that data through **tools**: plain Python functions in `tools.py`. The model sees each function's name, arguments and docstring and decides when to call it. Called directly, they are ordinary functions:
'''),
    code('''
import json

from tools import compute_ratios, read_filing, read_financials, read_news

financials = read_financials("COST")
print("read_financials ->", json.loads(financials))
print("\\ncompute_ratios  ->", compute_ratios(financials))
print("\\nread_filing (first 400 chars) ->\\n", read_filing("COST")[:400], "...")
print("\\nread_news('TSLA') ->", read_news("TSLA"))
'''),
    md('''
**What to notice:** `compute_ratios` is deterministic arithmetic, so the memo's numbers come from code, not from the model's memory; and an unknown ticker gets a helpful message instead of an error, which the agent can read and act on.

---
## Part 4 · The lead and its three analysts

Each analyst is a small config: a name, a description the lead reads to decide whom to delegate to, a system prompt, and its tools. Each one only sees its own tools and its own conversation, which keeps contexts small.
'''),
    code('''
from agent import FILINGS_ANALYST, FINANCIALS_ANALYST, LEAD_SYSTEM_PROMPT, NEWS_ANALYST

for analyst in (FILINGS_ANALYST, NEWS_ANALYST, FINANCIALS_ANALYST):
    print(analyst["name"])
    print("  tools:      ", ", ".join(t.__name__ for t in analyst["tools"]))
    print("  description:", analyst["description"], "\\n")
'''),
    md('''
The lead gets the plan as its system prompt. It never reads the data itself; it delegates with the built-in `task()` tool, then synthesizes:
'''),
    code('''
print(LEAD_SYSTEM_PROMPT)
'''),
    md('''
---
## Part 5 · Skill and memory: instructions that live in files

Two kinds of instructions live **outside** the code, as Markdown files the agent reads at run time:

| File | What it is | Who changes it |
|---|---|---|
| `skills/memo-house-style/SKILL.md` | a **skill**: how to write the memo (sections, disclaimer, tone). The agent loads it only when it needs it. | developers (the agent is denied write access) |
| `memory/AGENTS.md` | **memory**: house preferences that shape every run | the agent, through `save_house_preference`, only after a person approves |
'''),
    code('''
from paths import MEMORY_PATH, REPO_ROOT

print((REPO_ROOT / "skills" / "memo-house-style" / "SKILL.md").read_text())
print("=" * 70)
print(MEMORY_PATH.read_text())
'''),
    md('''
---
## Part 6 · The compiled graph

`build_agent()` calls `create_deep_agent(...)`, which compiles a LangGraph graph: the model node, the tool node, and middleware for planning, the filesystem, subagents, skills, memory and approvals. Building it doesn't call the model, so no key is needed:
'''),
    code('''
from agent import build_agent

show_graph(build_agent())
'''),
    md('''
**What to notice:** the graph is small and generic: a model node, a tools node, and middleware around them. Planning, delegation and approvals aren't extra nodes you wire by hand; they are tools and middleware that `deepagents` adds. Compare Fraud Guard, where every step is an explicit node.

---
## Part 7 · Recap and next steps

**What you saw:** the desk's data, its tools called by hand, the three analyst configs, the lead's plan, the skill and memory files, and the compiled graph, all without an API key.

**Next:** `01_one_analyst.ipynb` runs a single analyst against a real model (about 3 model calls).
'''),
])

# ============================================================================= 01
save("01_one_analyst.ipynb", [
    md('''
# 01 · One analyst on its own: a ReAct agent with two tools

**You'll learn:** how one analyst works in isolation: the model reads its instructions, decides which tool to call, reads the result, and writes a finding. This is exactly what each subagent does inside the full desk.

**Time:** about 5 minutes · **Cost:** about 3 model calls · **Needs:** a Gemini (or OpenAI) key.

```mermaid
flowchart LR
  T["task: analyze COST"] --> M{"model decides"}
  M -->|"call"| R["read_financials('COST')"]
  R --> M
  M -->|"call"| C["compute_ratios(json)"]
  C --> M
  M -->|"done"| F["finding: 2-4 sentences"]
```

| Part | What it covers |
|---|---|
| 1 | Setup |
| 2 | Run the financials analyst |
| 3 | Read its trace, step by step |
| 4 | Recap |
'''),
    md('''
---
## Part 1 · Setup
''' + SETUP_NOTE),
    code(SETUP),
    md('''
---
## Part 2 · Run the financials analyst

`create_agent` (LangChain) builds a ReAct agent from a model, a list of tools and a system prompt. Here it gets exactly the financials analyst's config from `agent.py`, including its middleware: `DedupeToolCalls` (in `middleware.py`) drops a tool call that exactly repeats another one in the same reply.
'''),
    code('''
from langchain.agents import create_agent

from agent import FINANCIALS_ANALYST, SUBAGENT_MODEL

analyst = create_agent(
    model=SUBAGENT_MODEL,
    tools=FINANCIALS_ANALYST["tools"],
    system_prompt=FINANCIALS_ANALYST["system_prompt"],
    middleware=FINANCIALS_ANALYST["middleware"],  # [DedupeToolCalls()]
)
print("SYSTEM PROMPT:", FINANCIALS_ANALYST["system_prompt"])

result = analyst.invoke({"messages": [{"role": "user", "content": "Analyze COST."}]})
print("\\nFINDING:\\n", result["messages"][-1].text)
'''),
    md('''
---
## Part 3 · Read its trace, step by step

The conversation is the trace. Each **model turn** is one decision: either some tool calls (a model may request several at once, run in parallel) or the final answer. Each tool call then gets its own result.
'''),
    code('''
from collections import Counter

turn = 0
for message in result["messages"]:
    kind = type(message).__name__
    if kind == "AIMessage":
        turn += 1
        if message.tool_calls:
            names = [call["name"] for call in message.tool_calls]
            print(f"model turn {turn}: {len(names)} tool call(s) -> {', '.join(names)}")
            for call in message.tool_calls:
                print(f"    {call['name']}({str(call['args'])[:70]})")
            repeats = [name for name, n in Counter(names).items() if n > 1]
            if repeats:
                print(f"    (asked for {', '.join(repeats)} more than once in the same turn)")
        else:
            print(f"model turn {turn}: final answer -> {message.text[:110]}...")
    elif kind == "ToolMessage":
        print(f"  result of {message.name}: {str(message.content)[:90]!r}")
    else:
        print(f"{kind}: {message.text[:100]}")
'''),
    md('''
**What to notice:**
- Nobody told the model the order of calls: it read the tools' descriptions and chose `read_financials`, then `compute_ratios` on the result.
- A model can request **several tool calls in one turn**; they run in parallel. Sometimes it requests the **same** call twice (`gpt-4o-mini` occasionally does this with `read_financials`). Nothing in the API removes the repeat, so `DedupeToolCalls` does: it keeps the first of any calls with the same tool and arguments and prints *"skipped duplicate tool call(s)"* when it drops one. Parallel calls with different arguments are kept: they are how the lead sends work to all three analysts at once.
- In the full desk, the lead runs three of these analysts at once, each in its own context, through the `task()` tool.

---
## Part 4 · Recap

**What happened:** one analyst = model + tools + prompt, looping until it has an answer.

**Next:** `02_full_desk.ipynb` runs the lead and all three analysts and pauses for your approval before publishing (about 15-20 model calls).
'''),
])

# ============================================================================= 02
save("02_full_desk.ipynb", [
    md('''
# 02 · The full desk: plan, delegate, approve, publish

**You'll learn:** how the lead plans with a to-do list, delegates to all three analysts, writes their findings to its filesystem, reads the house-style skill, drafts the memo, and **pauses** for a person before `publish_memo` runs. Then you approve it, or reject it with feedback and watch it revise.

**Time:** about 5 minutes · **Cost:** about 15-20 model calls (most of a free Gemini key's daily quota) · **Needs:** a Gemini (or OpenAI) key.

```mermaid
flowchart LR
  A["invoke: Research COST"] --> R["lead + 3 analysts work"]
  R --> I{"interrupt before<br/>publish_memo"}
  I -->|"you: approve"| P["memo/COST.md written"]
  I -->|"you: reject + feedback"| R
```

| Part | What it covers | Code |
|---|---|---|
| 1 | Setup | |
| 2 | Start the run and watch it work | `run.py`, `progress.py` |
| 3 | Your decision | `approval.py` |
| 4 | The published memo and the bill | |
| 5 | Recap and things to try | |
'''),
    md('''
---
## Part 1 · Setup
''' + SETUP_NOTE),
    code(SETUP),
    md('''
---
## Part 2 · Start the run and watch it work

This is what `run.py` does. The callback handler prints the plan, each delegation and each tool call live, and counts model calls and tokens. A checkpointer is required: it is what lets the run **pause** and later resume.
'''),
    code('''
import uuid
from pathlib import Path

from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from rich.console import Console

from agent import build_agent
from guardrails import DEFAULT_MAX_TOKENS, RECURSION_LIMIT
from progress import DemoCallbackHandler

TICKER = "COST"  # or "NVDA"
Path("memo", f"{TICKER}.md").unlink(missing_ok=True)  # so Part 4 only shows a memo from this run

console = Console()
agent = build_agent(checkpointer=MemorySaver())
handler = DemoCallbackHandler(console, max_tokens=DEFAULT_MAX_TOKENS)
config = {
    "configurable": {"thread_id": f"notebook-{TICKER}-{uuid.uuid4().hex[:6]}"},
    "callbacks": [handler],
    "recursion_limit": RECURSION_LIMIT,
}
result = agent.invoke(
    {"messages": [{"role": "user", "content": f"Research {TICKER} and write an investment memo."}]},
    config=config,
    version="v2",
)
print("\\npaused for approval:", [i.value["action_requests"][0]["name"] for i in result.interrupts])
'''),
    md('''
The run has stopped **before** `publish_memo` executes. The draft is in the tool call's arguments; nothing has been written to `memo/` yet:
'''),
    code('''
from IPython.display import Markdown

request = result.interrupts[0].value["action_requests"][0]
print("tool:", request["name"])
Markdown(request["args"].get("memo_markdown", str(request["args"])))
'''),
    md('''
---
## Part 3 · Your decision

Set `DECISION` and run the cell. `"approve"` lets `publish_memo` run. `"reject"` sends `FEEDBACK` back to the lead, which revises and asks again (the loop shows each new draft). If the lead also asks to save a house preference to memory, that is gated too and approved here.
'''),
    code('''
DECISION = "approve"  # or "reject"
FEEDBACK = "Hedge the stance more and quantify the top risk."  # used only for "reject"

decision = {"type": "approve"} if DECISION == "approve" else {"type": "reject", "message": FEEDBACK}
while result.interrupts:
    request = result.interrupts[0].value["action_requests"][0]
    if request["name"] != "publish_memo":
        print("approving", request["name"], request["args"])
        decision = {"type": "approve"}
    result = agent.invoke(Command(resume={"decisions": [decision]}), config=config, version="v2")
    decision = {"type": "approve"}  # approve any revised draft (rerun with "reject" to iterate by hand)
    if result.interrupts:
        print("\\nnew request:", result.interrupts[0].value["action_requests"][0]["name"])
'''),
    md('''
---
## Part 4 · The published memo and the bill
'''),
    code('''
from pathlib import Path

memo = Path("memo") / f"{TICKER}.md"
print("written:", memo, f"({memo.stat().st_size:,} bytes)\\n" if memo.exists() else "(not written)")
handler.print_usage_summary()
Markdown(memo.read_text()) if memo.exists() else None
'''),
    md('''
**What to notice:** the lead planned, delegated to three analysts in parallel, kept their findings, followed the skill's required sections and disclaimer, and still could not publish without you. The usage line shows what one memo costs in model calls and tokens.

---
## Part 5 · Recap and things to try

- Rerun Part 3 with `DECISION = "reject"` and your own feedback, and compare the drafts.
- Set `TICKER = "NVDA"` and compare the memo with COST's.
- After a run that saved a preference, look at `memory/AGENTS.md`; reset it with `git checkout memory/AGENTS.md`.

**Next:** `03_guardrails_and_memory.ipynb`: the token budget, approval gates, permissions and memory (about 1 model call).
'''),
])

# ============================================================================= 03
save("03_guardrails_and_memory.ipynb", [
    md('''
# 03 · Guardrails and memory

**You'll learn:** the five things that keep an autonomous agent in bounds here: a **token budget**, a **recursion limit**, **approval gates** on chosen tools, **filesystem permissions** and a **duplicate-call filter**, plus how **memory** persists between runs.

**Time:** about 5 minutes · **Cost:** about 1 model call · **Needs:** a key for Part 2 only.

| Part | What it covers | Code |
|---|---|---|
| 1 | Setup | |
| 2 | Token budget: stop a run that spends too much | `guardrails.py`, `progress.py` |
| 3 | Approval gates and permissions | `agent.py` |
| 4 | Duplicate tool calls | `middleware.py` |
| 5 | Memory: what persists between runs | `tools.py`, `memory/AGENTS.md` |
| 6 | Recap | |
'''),
    md('''
---
## Part 1 · Setup
''' + SETUP_NOTE),
    code(SETUP),
    md('''
---
## Part 2 · Token budget: stop a run that spends too much

`DemoCallbackHandler` adds up tokens after **every** model call across the lead and all subagents, and raises `TokenBudgetExceeded` the moment the total crosses `max_tokens`. With a deliberately tiny budget the run stops after its first call:
'''),
    code('''
from langgraph.checkpoint.memory import MemorySaver
from rich.console import Console

from agent import build_agent
from guardrails import DEFAULT_MAX_TOKENS, RECURSION_LIMIT, TokenBudgetExceeded
from progress import DemoCallbackHandler

handler = DemoCallbackHandler(Console(), max_tokens=1_000)
try:
    build_agent(checkpointer=MemorySaver()).invoke(
        {"messages": [{"role": "user", "content": "Research COST and write an investment memo."}]},
        config={"configurable": {"thread_id": "budget-demo"}, "callbacks": [handler], "recursion_limit": RECURSION_LIMIT},
        version="v2",
    )
except TokenBudgetExceeded as exc:
    print("stopped:", exc)
handler.print_usage_summary()
print(f"\\ndefaults: max_tokens={DEFAULT_MAX_TOKENS:,} per run, recursion_limit={RECURSION_LIMIT} steps")
'''),
    md('''
**What to notice:** one call was enough to cross 1,000 tokens (the lead's system prompt and tool definitions alone are several thousand). The real default is 200,000; a clean run uses about 95,000-130,000. `recursion_limit` (100 graph steps, about 25 lead turns) is a second, cheaper backstop against loops.

---
## Part 3 · Approval gates and permissions

Two tools are gated by default: `publish_memo` (the irreversible action) and `save_house_preference` (its effect outlasts the run). `run.py --require-approval` changes the list; these are all the tools that can be gated:
'''),
    code('''
from agent import DEFAULT_INTERRUPT_TOOLS, GATEABLE_TOOLS

print("gated by default:", DEFAULT_INTERRUPT_TOOLS)
print("can be gated:    ", sorted(GATEABLE_TOOLS))
'''),
    md('''
Permissions are separate: `FilesystemPermission` rules deny the agent's file tools any write to `/skills/` and `/memory/`. The skill can't be rewritten by the model, and memory only changes through the dedicated, gated `save_house_preference` tool (a live run once showed the model corrupting the file through a generic `edit_file`).

---
## Part 4 · Duplicate tool calls

A model may request several tool calls in one reply, and sometimes repeats one exactly. `DedupeToolCalls` (`middleware.py`, attached to the lead and all three analysts) keeps the first of any identical calls, right as the model replies: before the tools run and before the approval gate, so a duplicated `publish_memo` can't ask for approval twice. Here a scripted fake model (no API key) asks for `read_financials('COST')` twice in one reply:'''),
    code('''
from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

from middleware import DedupeToolCalls


class ScriptedModel(GenericFakeChatModel):  # replies with a fixed script, no API call
    def bind_tools(self, tools, **kwargs):
        return self


runs = []


@tool
def read_financials(ticker: str) -> str:
    \"\"\"Read financials for a ticker.\"\"\"
    runs.append(ticker)
    return '{"revenue_usd_millions": 275235}'


def scripted_reply():
    # Reply 1 asks for the same call twice; reply 2 is the final answer.
    return ScriptedModel(messages=iter([
        AIMessage("", tool_calls=[
            {"name": "read_financials", "args": {"ticker": "COST"}, "id": "call_1"},
            {"name": "read_financials", "args": {"ticker": "COST"}, "id": "call_2"},  # exact repeat
        ]),
        AIMessage("Revenue was $275B."),
    ]))


for label, middleware in (("without the filter", []), ("with DedupeToolCalls", [DedupeToolCalls()])):
    runs.clear()
    agent = create_agent(model=scripted_reply(), tools=[read_financials], middleware=middleware)
    agent.invoke({"messages": [{"role": "user", "content": "Analyze COST."}]})
    print(f"{label:22} -> read_financials ran {len(runs)} time(s)")
'''),
    md('''
**What to notice:** without the filter both identical calls run; with it the tool runs once and the run prints what it skipped. Only exact repeats in **one** reply are dropped: calls with different arguments (the lead's three `task()` calls) still run in parallel, and a model can still repeat a call in a later turn, e.g. to re-read a file after editing it.

---
## Part 5 · Memory: what persists between runs

`memory/AGENTS.md` is loaded into the lead's context on every run. `save_house_preference` appends one bullet. Calling the tool directly (no model) shows the effect, and the cell restores the file afterwards:
'''),
    code('''
from paths import MEMORY_PATH
from tools import save_house_preference

before = MEMORY_PATH.read_text()
print(save_house_preference("Lead with the single most important number in the Summary."))
print(MEMORY_PATH.read_text())
MEMORY_PATH.write_text(before)  # restore, so this demo doesn't change future runs
print("(restored)")
'''),
    md('''
**What to notice:** memory is just a file, which makes it easy to inspect, diff and reset (`git checkout memory/AGENTS.md`), and it's why writing to it is gated behind a person.

---
## Part 6 · Recap

| Guardrail | Where | What it prevents |
|---|---|---|
| token budget | `guardrails.py`, `progress.py` | a stuck run burning money |
| recursion limit | `guardrails.py` | infinite loops |
| approval gates | `agent.py: interrupt_on` | publishing or changing memory without a person |
| permissions | `agent.py: FilesystemPermission` | the model rewriting its own skill or memory |
| duplicate-call filter | `middleware.py: DedupeToolCalls` | the same tool call running twice from one reply |
'''),
])

# Remove cached diagram images that no notebook uses any more.
for stale in DIAGRAMS.glob("*.png"):
    if stale.name not in _used_diagrams:
        stale.unlink()
