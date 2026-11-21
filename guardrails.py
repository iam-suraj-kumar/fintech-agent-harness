"""Caps and cost accounting that bound a single CLI invocation."""

# Illustrative only, not billing-grade — update if OpenAI's published prices
# move. Per-million-token, (input, output). Models not listed here still get
# a token count in the summary, just no dollar estimate.
PRICING_PER_MILLION_TOKENS = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
}

# Bounds one full CLI invocation (research + synthesis + any reject/retry
# cycles), not a single request or a fleet of users — this is a single-user
# demo script, so "per request/user/global" collapses to one knob.
#
# Raised from 150K after switching data/snapshots/ from terse illustrative
# summaries to real, denser 10-K/news content on 2026-07-14: a clean run
# with the real data now costs ~150K tokens on its own (a live run finished
# at 149,952/150,000, uncomfortably close), leaving almost no headroom for
# the lead's known tendency to occasionally re-read findings it already
# has in context despite being told not to.
DEFAULT_MAX_TOKENS = 200_000

# LangGraph counts graph steps, and each lead turn is four of them: the model,
# TodoListMiddleware.after_model, HumanInTheLoopMiddleware.after_model, then the
# tools. A run that delegates in parallel needs ~10-12 turns (~40-48 steps); a
# model that delegates one analyst at a time and re-reads its findings needs
# more (gpt-4o-mini hit 50 that way before publishing). 100 steps (~25 turns)
# leaves room for that and a reject-and-retry cycle while still stopping a
# genuine loop; the token budget above stays the main cost cap.
RECURSION_LIMIT = 100


class TokenBudgetExceeded(Exception):
    """Raised when a run's cumulative token usage crosses --max-tokens."""


def lookup_price(model_name: str) -> tuple[float, float] | None:
    """Match a dated model snapshot (e.g. "gpt-4o-mini-2024-07-18", what the
    API actually returns) against PRICING_PER_MILLION_TOKENS' bare model
    names. Longest key first so "gpt-4o-mini-..." doesn't false-match the
    "gpt-4o" entry before the more specific "gpt-4o-mini" one is tried."""
    for known_model in sorted(PRICING_PER_MILLION_TOKENS, key=len, reverse=True):
        if model_name.startswith(known_model):
            return PRICING_PER_MILLION_TOKENS[known_model]
    return None
