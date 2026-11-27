import json

from tools import (
    compute_ratios,
    publish_memo,
    read_financials,
    read_filing,
    read_news,
    save_house_preference,
)


def test_read_filing_returns_snapshot_for_known_ticker():
    result = read_filing("COST")
    assert "Costco" in result


def test_read_filing_returns_error_for_unknown_ticker():
    result = read_filing("ZZZZ")
    assert "No snapshot for ticker 'ZZZZ'" in result
    assert "COST" in result
    assert "NVDA" in result


def test_read_news_returns_snapshot_for_known_ticker():
    result = read_news("NVDA")
    assert "AI" in result


def test_read_news_returns_error_for_unknown_ticker():
    result = read_news("ZZZZ")
    assert "No snapshot for ticker 'ZZZZ'" in result


def test_read_financials_returns_valid_json_for_known_ticker():
    result = read_financials("COST")
    data = json.loads(result)
    assert data["ticker"] == "COST"
    assert data["revenue_usd_millions"] > 0


def test_read_financials_returns_error_for_unknown_ticker():
    result = read_financials("ZZZZ")
    assert "No snapshot for ticker 'ZZZZ'" in result


def test_compute_ratios_computes_expected_values():
    financials = json.dumps(
        {
            "revenue_usd_millions": 110,
            "prior_year_revenue_usd_millions": 100,
            "net_income_usd_millions": 11,
            "total_debt_usd_millions": 20,
            "total_equity_usd_millions": 40,
        }
    )

    result = json.loads(compute_ratios(financials))

    assert result["revenue_growth_pct"] == 10.0
    assert result["net_margin_pct"] == 10.0
    assert result["debt_to_equity"] == 0.5


def test_publish_memo_writes_file_and_returns_confirmation(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    result = publish_memo("cost", "# Memo\n\nDemo output for illustration only — not investment advice.")

    memo_path = tmp_path / "memo" / "COST.md"
    assert memo_path.exists()
    assert "Demo output for illustration only" in memo_path.read_text()
    assert "COST.md" in result


def test_save_house_preference_appends_bullet_and_preserves_existing_content(tmp_path, monkeypatch):
    memory_file = tmp_path / "AGENTS.md"
    memory_file.write_text("# Prefs\n\n- existing bullet\n")
    monkeypatch.setattr("tools.MEMORY_PATH", memory_file)

    result = save_house_preference("always mention regulatory risk")

    content = memory_file.read_text()
    assert "existing bullet" in content
    assert "always mention regulatory risk" in content
    assert "AGENTS.md" in result


def test_save_house_preference_strips_whitespace(tmp_path, monkeypatch):
    memory_file = tmp_path / "AGENTS.md"
    memory_file.write_text("# Prefs\n")
    monkeypatch.setattr("tools.MEMORY_PATH", memory_file)

    save_house_preference("  a preference with padding  \n")

    assert "- a preference with padding\n" in memory_file.read_text()


def test_compute_ratios_reports_missing_fields_instead_of_raising():
    # A model once passed an edited copy of the JSON; the agent must be able to recover.
    result = compute_ratios(json.dumps({"ticker": "COST", "revenue_usd_millions": 100}))
    assert result.startswith("Error:")
    assert "prior_year_revenue_usd_millions" in result


def test_compute_ratios_reports_invalid_json_instead_of_raising():
    assert compute_ratios("not json").startswith("Error:")
