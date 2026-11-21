"""Live run progress: a LangChain callback handler that prints each tool/LLM
call as it happens and tracks token usage/cost. Fires automatically during
agent.invoke() — contrast with approval.py, which is only invoked explicitly
from run.py's interrupt loop."""

from langchain_core.callbacks import BaseCallbackHandler
from rich.console import Console
from rich.panel import Panel

from guardrails import TokenBudgetExceeded, lookup_price

STATUS_GLYPH = {"pending": "○", "in_progress": "◐", "completed": "✓"}
STATUS_STYLE = {"pending": "dim", "in_progress": "yellow", "completed": "green"}

FILE_VERB = {"write_file": "wrote", "read_file": "read", "edit_file": "edited"}

SUBAGENT_COLOR = {
    "filings-analyst": "cyan",
    "news-analyst": "magenta",
    "financials-analyst": "green",
}


class DemoCallbackHandler(BaseCallbackHandler):
    """Prints each tool call as it happens and tracks token usage/cost.

    Deep agents run subagents synchronously inside the `task` tool, and
    langgraph's config propagation (see the `task` tool's own comment in
    deepagents/middleware/subagents.py) forwards our callbacks into that
    nested run automatically — so this also sees each subagent's internal
    tool calls (read_filing, compute_ratios, ...), tagged via parent_run_id
    to the delegation that spawned them, and every model call across the
    lead and all three subagents for the token/cost total below.
    """

    # LangChain's callback manager swallows exceptions raised from handler
    # methods by default — logs "Error in X callback" and keeps going. A live
    # run confirmed this the hard way: on_llm_end's TokenBudgetExceeded was
    # silently logged three times while the run kept spending, only stopping
    # ~110K tokens later when the unrelated recursion_limit backstop tripped.
    # raise_error=True is what actually lets the exception propagate.
    raise_error = True

    def __init__(self, console: Console, max_tokens: int | None = None) -> None:
        self.console = console
        self.max_tokens = max_tokens
        self._subagent_by_run: dict = {}
        self.input_tokens = 0
        self.output_tokens = 0
        self.cost_usd = 0.0
        self.llm_calls = 0  # model requests: what free-tier daily quotas count
        self.unpriced_models: set[str] = set()

    def _nested_label(self, parent_run_id):
        subagent = self._subagent_by_run.get(parent_run_id)
        if not subagent:
            return "", ""
        color = SUBAGENT_COLOR.get(subagent, "white")
        return "  ", f"[{color}]{subagent}[/{color}] "

    def on_tool_start(self, serialized, input_str, *, run_id, parent_run_id=None, inputs=None, **kwargs):
        name = serialized.get("name", "tool")
        call_args = inputs or {}
        indent, prefix = self._nested_label(parent_run_id)

        if name == "task":
            subagent = call_args.get("subagent_type", "subagent")
            self._subagent_by_run[run_id] = subagent
            color = SUBAGENT_COLOR.get(subagent, "white")
            self.console.print(f"[bold {color}]→ delegating to {subagent}[/bold {color}]")
        elif name == "write_todos":
            self._print_todos(call_args.get("todos", []))
        elif name in FILE_VERB:
            path = call_args.get("file_path", "")
            self.console.print(f"{indent}[dim]{prefix}{FILE_VERB[name]} {path}[/dim]")
        elif name == "save_house_preference":
            self.console.print(f"{indent}[dim]{prefix}saving house preference[/dim]")
        elif name == "publish_memo":
            pass  # rendered explicitly by approval.handle_interrupt
        else:
            self.console.print(f"{indent}[dim]{prefix}{name}[/dim]")

    def on_tool_end(self, output, *, run_id, parent_run_id=None, **kwargs):
        subagent = self._subagent_by_run.pop(run_id, None)
        if subagent:
            color = SUBAGENT_COLOR.get(subagent, "white")
            self.console.print(f"[{color}]✓ {subagent} done[/{color}]")

    def on_tool_error(self, error, *, run_id, parent_run_id=None, **kwargs):
        subagent = self._subagent_by_run.pop(run_id, None)
        label = f"{subagent} " if subagent else ""
        self.console.print(f"[bold red]✗ {label}failed: {error}[/bold red]")

    def on_llm_end(self, response, *, run_id, parent_run_id=None, **kwargs):
        self.llm_calls += 1
        for generation_list in response.generations:
            for generation in generation_list:
                message = getattr(generation, "message", None)
                usage = getattr(message, "usage_metadata", None) if message else None
                if not usage:
                    continue
                model_name = (message.response_metadata or {}).get("model_name", "")
                self.input_tokens += usage.get("input_tokens", 0)
                self.output_tokens += usage.get("output_tokens", 0)
                prices = lookup_price(model_name)
                if prices:
                    input_price, output_price = prices
                    self.cost_usd += usage.get("input_tokens", 0) / 1_000_000 * input_price
                    self.cost_usd += usage.get("output_tokens", 0) / 1_000_000 * output_price
                elif model_name:
                    self.unpriced_models.add(model_name)

        if self.max_tokens is not None and self.total_tokens > self.max_tokens:
            raise TokenBudgetExceeded(
                f"Cumulative usage hit {self.total_tokens:,} tokens, over the "
                f"{self.max_tokens:,} cap (--max-tokens)."
            )

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    def print_usage_summary(self) -> None:
        cost_note = f", ~${self.cost_usd:.4f}" if self.cost_usd else ""
        if self.unpriced_models:
            cost_note += f" (no price on file for {', '.join(sorted(self.unpriced_models))})"
        self.console.print(
            f"[dim]model calls: {self.llm_calls} · tokens: {self.input_tokens:,} in / {self.output_tokens:,} out "
            f"/ {self.total_tokens:,} total{cost_note}[/dim]"
        )

    def _print_todos(self, todos):
        if not todos:
            return
        lines = []
        for todo in todos:
            status = todo.get("status", "pending")
            glyph = STATUS_GLYPH.get(status, "○")
            style = STATUS_STYLE.get(status, "dim")
            lines.append(f"[{style}]{glyph} {todo.get('content', '')}[/{style}]")
        self.console.print(Panel("\n".join(lines), title="Plan", border_style="blue", expand=False))
