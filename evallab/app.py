"""The app under test: "Stacktrace Sherpa" - paste an error, get an explanation and a fix.

PROMPTS holds every version of its system prompt. v1 is the naive first draft that
shipped; v2 was written *after* error analysis on v1 traces (see README).
"""

from __future__ import annotations

PROMPTS: dict[str, str] = {
    "v1": (
        "You are Stacktrace Sherpa, a friendly assistant for developers. "
        "The user will paste an error message. Explain what the error means and how to fix it."
    ),
}

APP_MAX_TOKENS = 450


def answer(provider, user_message: str, version: str = "v1") -> str:
    return provider.complete(PROMPTS[version], user_message, max_tokens=APP_MAX_TOKENS, temperature=0.3)
