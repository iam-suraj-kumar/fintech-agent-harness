"""Which chat model get_llm() builds for each LLM_PROVIDER / LLM_MODEL setting."""

import pytest

import llm


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for var in ("LLM_PROVIDER", "LLM_MODEL", "GEMINI_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(var, raising=False)


def test_gemini_is_the_default(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    model = llm.get_llm()
    assert type(model).__name__ == "ChatGoogleGenerativeAI"
    assert llm.llm_model() == "gemini-3.5-flash"
    assert llm.api_key_var() == "GEMINI_API_KEY"


def test_openai_with_model_override(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "gpt-4o")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    model = llm.get_llm()
    assert type(model).__name__ == "ChatOpenAI"
    assert model.model_name == "gpt-4o"
    assert llm.api_key_var() == "OPENAI_API_KEY"


def test_settings_are_read_at_call_time(monkeypatch):
    assert llm.llm_provider() == "gemini"
    monkeypatch.setenv("LLM_PROVIDER", "OpenAI")
    assert llm.llm_provider() == "openai"
    assert llm.llm_model() == "gpt-4o-mini"


def test_building_without_a_key_still_works():
    # graph.py and the tests build the agent without calling the model.
    assert type(llm.get_llm()).__name__ == "ChatGoogleGenerativeAI"


def test_unknown_provider_is_rejected(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mistral")
    with pytest.raises(ValueError, match="gemini.*openai"):
        llm.get_llm()
