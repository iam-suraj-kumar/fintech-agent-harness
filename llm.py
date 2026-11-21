"""The chat model every agent uses: Google Gemini by default, or OpenAI.

Chosen in .env (or the environment):

    LLM_PROVIDER=gemini        # or "openai"
    GEMINI_API_KEY=...         # or OPENAI_API_KEY=... for openai
    LLM_MODEL=                 # optional override of the provider's default model
"""

import os

from langchain_core.language_models.chat_models import BaseChatModel

# Each provider has its own default model.
_DEFAULT_MODEL = {"gemini": "gemini-3.5-flash", "openai": "gpt-4o-mini"}
_KEY_VAR = {"gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY"}

# A full research run makes 10-16 model calls, three subagents at a time, so
# rate-limit (429) and overload (503) errors are retried with backoff.
_MAX_RETRIES = 6
_TIMEOUT_SECONDS = 120

# Building the agent (graph.py, tests) creates the model but never calls it,
# so a missing key gets a placeholder; the first real call then fails with the
# provider's own authentication error.
_PLACEHOLDER_KEY = "not-set"


def llm_provider() -> str:
    # Read at call time, not import time, so a later load_dotenv() or a
    # notebook setting still takes effect.
    return (os.environ.get("LLM_PROVIDER") or "gemini").lower()


def llm_model() -> str:
    return os.environ.get("LLM_MODEL") or _DEFAULT_MODEL.get(llm_provider(), "")


def api_key_var() -> str:
    """Name of the environment variable holding the current provider's key."""
    return _KEY_VAR.get(llm_provider(), "?")


def get_llm(**kwargs) -> BaseChatModel:
    """Chat model for LLM_PROVIDER, model from LLM_MODEL or the provider default.

    Returns a LangChain chat model, so deepagents' tool calling works the same
    with either provider.
    """
    provider = llm_provider()
    key = os.environ.get(api_key_var()) or _PLACEHOLDER_KEY
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=llm_model(),
            google_api_key=key,
            # Thinking tokens add latency and cost; these agents mostly make tool calls.
            thinking_budget=0,
            max_retries=_MAX_RETRIES,
            timeout=_TIMEOUT_SECONDS,
            **kwargs,
        )
    if provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=llm_model(),
            api_key=key,
            max_retries=_MAX_RETRIES,
            timeout=_TIMEOUT_SECONDS,
            **kwargs,
        )
    raise ValueError(f"Unknown LLM_PROVIDER {provider!r}: use 'gemini' or 'openai'")
