import json
from pathlib import Path

from paths import MEMORY_PATH, missing_ticker_message, snapshot_path


def read_filing(ticker: str) -> str:
    """Read the summarized 10-K filing for a ticker."""
    path = snapshot_path(ticker, "filing_10k.md")
    if not path.exists():
        return missing_ticker_message(ticker)
    return path.read_text()


def read_news(ticker: str) -> str:
    """Read recent news and sentiment summaries for a ticker."""
    path = snapshot_path(ticker, "news.md")
    if not path.exists():
        return missing_ticker_message(ticker)
    return path.read_text()


def read_financials(ticker: str) -> str:
    """Read raw reported financial figures (as a JSON string) for a ticker."""
    path = snapshot_path(ticker, "financials.json")
    if not path.exists():
        return missing_ticker_message(ticker)
    return path.read_text()


RATIO_FIELDS = (
    "revenue_usd_millions",
    "prior_year_revenue_usd_millions",
    "net_income_usd_millions",
    "total_debt_usd_millions",
    "total_equity_usd_millions",
)


def compute_ratios(financials_json: str) -> str:
    """Compute revenue growth, net margin, and debt-to-equity from a financials JSON string.

    Pass the JSON exactly as read_financials returned it.
    """
    # Return problems as text the model can read and fix, instead of raising: a live
    # gpt-4o-mini run passed an edited copy of the JSON with fields missing, and an
    # exception there crashed the whole run.
    try:
        data = json.loads(financials_json)
    except (TypeError, ValueError) as exc:
        return f"Error: financials_json is not valid JSON ({exc}). Pass read_financials' output unchanged."
    missing = [field for field in RATIO_FIELDS if not isinstance(data.get(field), (int, float))]
    if missing:
        return (f"Error: financials_json is missing numeric field(s) {', '.join(missing)}. "
                "Pass read_financials' output unchanged.")
    revenue = data["revenue_usd_millions"]
    prior_revenue = data["prior_year_revenue_usd_millions"]
    net_income = data["net_income_usd_millions"]
    total_debt = data["total_debt_usd_millions"]
    total_equity = data["total_equity_usd_millions"]

    ratios = {
        "revenue_growth_pct": round((revenue - prior_revenue) / prior_revenue * 100, 2),
        "net_margin_pct": round(net_income / revenue * 100, 2),
        "debt_to_equity": round(total_debt / total_equity, 2),
    }
    return json.dumps(ratios, indent=2)


def publish_memo(ticker: str, memo_markdown: str) -> str:
    """Finalize and submit the investment memo for human approval.

    This is the ONLY way to finalize a memo. It is not interchangeable with
    write_file: calling write_file on a memo path instead of calling this
    tool skips the required human approval step entirely, and the memo will
    never reach the reviewer. Call this exactly once per memo, with the
    complete final markdown text, as the last step after synthesizing the
    memo from the analysts' findings.
    """
    ticker = ticker.upper()
    memo_dir = Path("memo")
    memo_dir.mkdir(exist_ok=True)
    memo_path = memo_dir / f"{ticker}.md"
    memo_path.write_text(memo_markdown)
    return f"Memo published to {memo_path}"


def save_house_preference(preference: str) -> str:
    """Append a new house preference bullet to memory/AGENTS.md, preserving existing content."""
    content = MEMORY_PATH.read_text()
    if not content.endswith("\n"):
        content += "\n"
    content += f"- {preference.strip()}\n"
    MEMORY_PATH.write_text(content)
    return f"Saved preference to {MEMORY_PATH}"
