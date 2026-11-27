# Analyst Desk — deepagents Fintech Demo

A conference-talk companion to the Fin repo's `Fraud Guard` LangGraph demo.
Where Fraud Guard shows a fraud-investigation pipeline built as hand-wired
LangGraph nodes/edges, Analyst Desk shows the same "watch an agent work"
beat through [`deepagents`](https://docs.langchain.com/oss/python/deepagents/overview) —
LangChain's higher-level agent harness built on top of LangGraph, with
built-in task planning, subagent delegation, a virtual filesystem, and
human-in-the-loop interrupts.

Given a ticker, the lead agent plans, delegates research to three
subagents, synthesizes an investment memo, and pauses for human approval
before finalizing it.

**Demo output for illustration only — not investment advice.**

## How to run it

Start with the notebooks, which explain each piece step by step, then use
the command-line demo (`run.py`) for the live terminal experience.

| Way | Needs | Best for |
|---|---|---|
| [Google Colab](#1-google-colab-no-install) | a browser and a model key | trying it with nothing installed |
| [Notebooks on your machine](#2-notebooks-on-your-machine) | Python 3.11+, `uv`, a key | learning, editing the code |
| [Command line](#3-command-line-the-live-demo) | the same | the live demo: plan panel, approval prompt |

**Model key:** a free [Google Gemini key](https://aistudio.google.com/apikey)
(Get API key → Create API key), or an [OpenAI key](https://platform.openai.com/api-keys).
Notebook 00 needs no key at all.

**Free-tier limit:** a free Gemini key allows about 20 model calls per model
per day, and one full memo takes about 15-20 (the run summary prints the
exact count). A `429 RESOURCE_EXHAUSTED` error means the quota is used up:
switch to `gemini-3.8-flash` (it has its own quota), wait a day, or enable
billing. A `503 UNAVAILABLE` means Google's servers are busy: retry, or
switch model.

### 1. Google Colab (no install)

1. Open a notebook with its button below (start with 00, go in order).
2. Add your key once: click the **key icon** (Secrets) in Colab's left
   sidebar → **Add new secret** → name `GEMINI_API_KEY`, paste the key,
   switch on **Notebook access**. *Using OpenAI?* Add `OPENAI_API_KEY`
   instead and set the **LLM_PROVIDER** dropdown in the first cell to `openai`.
3. **Runtime → Run all** (click **Run anyway** if Colab warns the notebook
   isn't from Google).

| Notebook | Open | What it covers | Key? | Model calls |
|---|---|---|---|---|
| 00_start_here | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/iam-suraj-kumar/fintech-agent-harness/blob/develop-gemini/notebooks/00_start_here.ipynb) | the problem, the data, the lead and its analysts, skill and memory, the compiled graph | no | 0 |
| 01_one_analyst | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/iam-suraj-kumar/fintech-agent-harness/blob/develop-gemini/notebooks/01_one_analyst.ipynb) | one analyst on its own: a ReAct agent choosing its tools | yes | ~3 |
| 02_full_desk | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/iam-suraj-kumar/fintech-agent-harness/blob/develop-gemini/notebooks/02_full_desk.ipynb) | the whole desk: plan, delegate, pause for your approval, publish | yes | ~15-20 |
| 03_guardrails_and_memory | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/iam-suraj-kumar/fintech-agent-harness/blob/develop-gemini/notebooks/03_guardrails_and_memory.ipynb) | token budget, approval gates, permissions, memory | yes | ~1 |

The first cell sets everything up by itself (about a minute the first time):
it clones this repo, installs `requirements.txt`, and reads your key. If
Colab asks to restart the session or a later cell fails to import, use
**Runtime → Restart session**, then **Run all** again.

### 2. Notebooks on your machine

You need Python 3.11+ and [`uv`](https://docs.astral.sh/uv/)
(`curl -LsSf https://astral.sh/uv/install.sh | sh` or `brew install uv`).

```bash
git clone -b develop-gemini https://github.com/iam-suraj-kumar/fintech-agent-harness.git
cd fintech-agent-harness
uv sync                # creates .venv with the locked dependencies (incl. Jupyter)
cp .env.example .env   # then put your key after GEMINI_API_KEY=
uv run jupyter lab notebooks/
```

| Notebook | What it covers | Key? |
|---|---|---|
| `00_start_here.ipynb` | the problem, the data, the lead and its analysts, skill and memory, the compiled graph | no |
| `01_one_analyst.ipynb` | one analyst on its own: a ReAct agent choosing its tools | yes |
| `02_full_desk.ipynb` | the whole desk: plan, delegate, pause for your approval, publish | yes |
| `03_guardrails_and_memory.ipynb` | token budget, approval gates, permissions, memory | yes |

Each notebook's first cell has **LLM_PROVIDER** and **LLM_MODEL** settings
that override `.env`. The notebooks are generated by
`scripts/make_notebooks.py`: edit that, then run
`uv run python scripts/make_notebooks.py notebooks`.

No `uv`? `requirements.txt` is pinned from `uv.lock`:
`python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt jupyterlab`.

### 3. Command line (the live demo)

```bash
uv run python run.py COST
# or, to skip the interactive approve/reject prompt:
uv run python run.py NVDA --auto-approve
```

(`uv run` picks up `.venv` automatically — if you'd rather activate it
once per shell instead, `source .venv/bin/activate` and then plain
`python run.py ...` works identically.)

`run.py` calls the agent directly in-process — no server, no browser.
It renders the run live in the terminal via `rich`: a plan panel that
updates as todos complete, colored delegation lines as the lead fans
work out to the three subagents, file operations as they happen, and a
proper approval panel with the memo rendered as real markdown. Approve
or reject (with feedback) when prompted; on reject the lead revises and
asks again. A token/cost summary prints after every run.

CLI flags (`uv run python run.py --help` for the full list):

| Flag | Default | Purpose |
|---|---|---|
| `--auto-approve` | off | Skip the interactive approval prompt (for scripted/CI runs) |
| `--max-tokens` | 200,000 | Abort the run if cumulative token usage crosses this cap |
| `--require-approval` | `publish_memo,save_house_preference` | Comma-separated tool names to gate behind human approval |

### Choosing a model

Every agent (the lead and all three analysts) gets its model from
`llm.py: get_llm()`. Settings in `.env`:

| Setting | Default | Meaning |
|---|---|---|
| `LLM_PROVIDER` | `gemini` | `gemini` or `openai` |
| `GEMINI_API_KEY` | (none) | needed when the provider is `gemini` |
| `OPENAI_API_KEY` | (none) | needed when the provider is `openai` |
| `LLM_MODEL` | `gemini-3.5-flash` / `gpt-4o-mini` | override the model for every agent |

Gemini runs with thinking off (the agents mostly make tool calls), and
every call retries rate-limit and overload errors with backoff. Building the
agent never calls the model, so `graph.py` and the structural tests work
without a key.

## Guardrails

Things worth knowing about for anyone extending this past a demo:

- **Token budget** — `--max-tokens` (default 200,000) aborts the run the
  moment cumulative usage across the lead and all three subagents crosses
  the cap, instead of letting a stuck agent keep spending. `run.py` also
  sets a `recursion_limit` of 100 graph steps (about 25 lead turns) as a second, cheaper backstop
  against genuine infinite loops. Both are single-user, single-run knobs —
  this is a CLI demo, not a multi-tenant service, so "per request / per
  user / global" collapses to one. Both live in `guardrails.py`.
- **Human-in-the-loop approval** — `interrupt_on` gates two tools behind
  human review by default: `publish_memo` (the one irreversible action —
  finalizes the memo) and `save_house_preference` (the one tool whose
  effects outlast the current run, since it persists to
  `memory/AGENTS.md` and silently shapes every future run). Extend or
  narrow this with `--require-approval`; see `agent.py`'s
  `GATEABLE_TOOLS`/`DEFAULT_INTERRUPT_TOOLS` for the full list of tools
  that can be gated.
- **Tracing** — uncomment the `LANGCHAIN_TRACING_V2` block in `.env.example`
  and every run traces to [LangSmith](https://smith.langchain.com): full
  input/output at every step, across the lead and all three subagents, no
  code changes required.
- **Evals** — `tests/test_agent_smoke.py` runs real end-to-end research +
  memo cycles against your configured model and checks the output, not just that
  it didn't crash: all six required sections present (`_assert_valid_memo`),
  the disclaimer line verbatim, no definitive buy/sell language anywhere in
  the memo (the one rule `skills/memo-house-style/SKILL.md` cares most
  about), and that the human-in-the-loop gates actually pause the run when
  configured to. Run with `uv run pytest` (the live-agent tests need the
  provider's key and skip cleanly without it; the rest always run).
- **Duplicate tool calls** — models can request several tool calls in one
  reply (the lead uses this to start all three analysts at once), and smaller
  models sometimes repeat one exactly (`gpt-4o-mini` once asked for
  `read_financials('COST')` twice). `middleware.py: DedupeToolCalls`, attached
  to the lead and every subagent, keeps the first of any calls with the same
  tool and arguments, as the model replies: before tools run and before the
  approval gate, so a duplicated `publish_memo` can't ask for approval twice.
  Calls with different arguments, and repeats in later turns, still run.
- **Capability scoping** — `FilesystemPermission` denies writes to
  `/skills/` and `/memory/`, and the agent's toolset is a fixed allowlist —
  there's no dynamic tool-loading for a "capability scoping" concern to
  apply to. Subagents are also already grounded in `data/snapshots/*`
  rather than parametric memory — they have no tool that lets them answer
  from anything else.

## Demo script

1. `uv run python run.py COST` — watch the plan panel populate, the
   fan-out to all three subagents render as colored delegation lines,
   then the pause at the memo approval panel showing the rendered memo.
   Approve it, watch it finish and write `memo/COST.md`.
2. `uv run python run.py NVDA` — same flow, compare how the memo differs
   given NVDA's very different growth/valuation/risk profile versus COST.
3. `uv run python run.py COST` again. At the approval prompt, reject with
   feedback, e.g. "hedge the stance more." Watch the lead revise and
   re-request approval.
4. After approving, run `git diff memory/AGENTS.md` in another
   terminal — show the new line the lead saved via
   `save_house_preference`, a dedicated append-only tool (a live test run
   showed that asking the model to hand-edit the file via the generic
   `edit_file` tool was unreliable — sometimes a no-op, once outright
   corrupted the file).
5. Recap: `deepagents` gives you planning, delegation, a filesystem,
   skills, memory, and approval gates out of the box — the same
   primitives Fraud Guard wired by hand as explicit LangGraph nodes and
   an `interrupt_before`.

**Before the next take:** run `git checkout memory/AGENTS.md` to reset
memory to its seeded baseline — otherwise repeated demo runs compound
each other's learned preferences.

## Architecture

```
                    ┌───────────────────────┐
                    │   Lead Research Agent │  create_deep_agent(...)
                    │   (write_todos, plans)│
                    └───────────┬───────────┘
                                │  task() delegates
              ┌─────────────────┼─────────────────┐
              ▼                 ▼                 ▼
     ┌────────────────┐ ┌────────────────┐ ┌────────────────────┐
     │ Filings Analyst │ │ News/Sentiment │ │ Financials Analyst │
     │ (10-K/10-Q read)│ │    Analyst     │ │  (ratios, trends)  │
     └────────┬────────┘ └────────┬───────┘ └──────────┬─────────┘
              └──────────────────┴────────────────────┘
                                ▼
                    lead writes each finding to
                    /findings/*.md (write_file, record only),
                    reads the memo-house-style skill (read_file),
                    synthesizes the memo from the findings
                    it already has
                                ▼
                    interrupt_on publish_memo, save_house_preference
                    (human approves/rejects in the CLI)
                                ▼
                    memo/<TICKER>.md written, run ends
```

Subagents report their finding as the text they return from the `task`
call — the lead uses that text directly for synthesis rather than
reading it back from disk, to keep the final model call's context
smaller (a live run once needed 43K tokens for that call against a 30K
TPM cap — re-reading findings already held in context was pure
duplication). The lead still writes findings to `/findings/*.md` for
the record and reads the skill file, exercising both `write_file` and
`read_file` — `deepagents` only attaches those tools to the main agent
automatically, not to subagents.

**A more detailed, diagram-heavy view** — execution flow, component
architecture, and every branch (approve/reject, token budget,
recursion limit) — lives in `docs/architecture.html`. It's a
self-contained page with no server or internet dependency; open it with
`open docs/architecture.html`.

**The literal compiled LangGraph** — the framework's own internal
node/middleware pipeline, not the conceptual diagrams above — via
`uv run python graph.py`. Prints Mermaid text (no image, no server, no
`langgraph dev`, no LangSmith account); paste it into a fenced
` ```mermaid ` block (GitHub renders it natively) or
[mermaid.live](https://mermaid.live) for an image. Building the agent
only constructs the graph, so this doesn't need an API key.
(`langgraph dev`/Studio was deliberately dropped from this repo earlier —
its single-worker dev server hit reproducible deadlocks on this exact
workload — so this is the supported way to see the graph, not that.)

### Module layout

The code is split by concern rather than kept in one script, so each file
has a single reason to change:

- **`agent.py`** — `build_agent()`: wires up `create_deep_agent(...)`, the
  three subagent configs, the lead's system prompt, and `interrupt_on`.
  The only file that knows how the graph itself is assembled.
- **`llm.py`** — `get_llm()`: the chat model every agent uses (Gemini by
  default, or OpenAI), from `LLM_PROVIDER` / `LLM_MODEL`.
- **`middleware.py`** — `DedupeToolCalls`: drops exact-duplicate tool calls
  from a model reply before they run.
- **`tools.py`** — the six functions the agent actually calls
  (`read_filing`, `read_news`, `read_financials`, `compute_ratios`,
  `publish_memo`, `save_house_preference`). Nothing else.
- **`paths.py`** — where the demo's static data and persistent memory
  file live on disk, and how a ticker resolves to a snapshot path.
  Used by `tools.py` and `agent.py`.
- **`guardrails.py`** — the caps and cost accounting that bound one CLI
  run: `TokenBudgetExceeded`, the pricing table, `DEFAULT_MAX_TOKENS`,
  `RECURSION_LIMIT`. No UI or LangChain-callback dependency — pure
  accounting logic.
- **`progress.py`** — `DemoCallbackHandler`, a LangChain callback handler
  that renders live progress (delegation, file ops, the plan panel) as
  it fires automatically during `agent.invoke()`.
- **`approval.py`** — the human-in-the-loop approval flow: rendering an
  interrupted tool call for review and collecting the reviewer's
  decision. Only invoked explicitly from `run.py`'s interrupt loop,
  unlike `progress.py`'s automatic callbacks.
- **`run.py`** — the CLI entrypoint. Just `argparse` and `main()`'s
  orchestration, importing everything above.
- **`graph.py`** — prints the compiled graph as Mermaid text. The one
  file that doesn't import `run.py`/`progress.py`/`approval.py` at all;
  it only needs `agent.py`.

## Project structure

```
pyproject.toml / uv.lock            # deps (uv-managed), pytest config
.env.example                        # LLM_PROVIDER, GEMINI_API_KEY / OPENAI_API_KEY, LLM_MODEL, LangSmith vars
llm.py                              # get_llm(): Gemini (default) or OpenAI chat model for every agent
middleware.py                       # DedupeToolCalls: drop exact-duplicate tool calls in one reply
requirements.txt                    # pinned from uv.lock, for pip / Colab
agent.py                            # create_deep_agent(...), subagent configs, interrupt_on
tools.py                            # read_filing/read_news/read_financials/compute_ratios/publish_memo/save_house_preference
paths.py                            # data/memory file locations, ticker resolution
guardrails.py                       # token budget, recursion limit, pricing table
progress.py                         # rich rendering: live tool/LLM call progress (automatic callback)
approval.py                         # rich rendering: human-in-the-loop approval prompts (explicit call)
run.py                              # CLI entrypoint (argparse + orchestration)
graph.py                            # prints the compiled graph as Mermaid text, no server needed
data/snapshots/                     # real, sourced data (Costco FY2025 10-K, NVIDIA FY2026 10-K, current news)
  COST/filing_10k.md, news.md, financials.json
  NVDA/filing_10k.md, news.md, financials.json
skills/memo-house-style/SKILL.md    # progressive-disclosure memo formatting rules
memory/AGENTS.md                    # persistent house preferences, editable by the agent
notebooks/                          # 00-03 walkthrough notebooks (generated; diagrams/ holds their images)
scripts/make_notebooks.py           # generates notebooks/
tests/                              # pytest suite — structural tests + live-agent evals
docs/architecture.html              # detailed diagrams: execution flow, components, branching/guardrails
docs/superpowers/specs/
  2026-07-11-analyst-desk-deepagents-design.md
docs/superpowers/plans/
  2026-07-11-analyst-desk-deepagents.md
```
