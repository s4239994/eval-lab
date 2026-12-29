"""LLM providers: Ollama (default, free, local), Anthropic (optional), Fake (CI).

All providers expose the same tiny interface: ``complete(system, user) -> str``.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field

DEFAULT_OLLAMA_MODEL = os.environ.get("EVAL_LAB_OLLAMA_MODEL", "llama3.2:3b")
DEFAULT_CLAUDE_MODEL = os.environ.get("EVAL_LAB_CLAUDE_MODEL", "claude-sonnet-5-5")


class Provider:
    name = "base"
    model = ""

    def complete(self, system: str, user: str, *, max_tokens: int = 600, temperature: float = 0.2) -> str:
        raise NotImplementedError


@dataclass
class OllamaProvider(Provider):
    model: str = DEFAULT_OLLAMA_MODEL
    host: str = field(default_factory=lambda: os.environ.get("OLLAMA_HOST", "http://localhost:11434"))
    name: str = "ollama"
    timeout: float = 1800.0
    num_ctx: int = 4096

    def complete(self, system: str, user: str, *, max_tokens: int = 600, temperature: float = 0.2) -> str:
        import httpx

        host = self.host if self.host.startswith("http") else f"http://{self.host}"
        r = httpx.post(
            f"{host.rstrip('/')}/api/chat",
            json={
                "model": self.model,
                "stream": False,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "options": {"temperature": temperature, "num_predict": max_tokens, "seed": 7, "num_ctx": self.num_ctx},
            },
            timeout=self.timeout,
        )
        r.raise_for_status()
        return r.json()["message"]["content"].strip()


@dataclass
class AnthropicProvider(Provider):
    """Optional Claude provider. Needs ANTHROPIC_API_KEY (or an `ant auth login` profile)."""

    model: str = DEFAULT_CLAUDE_MODEL
    name: str = "anthropic"

    def complete(self, system: str, user: str, *, max_tokens: int = 600, temperature: float = 0.2) -> str:
        import anthropic

        client = anthropic.Anthropic()
        # Short judge/app replies: keep effort low; thinking stays adaptive (the default).
        # Refusal fallback is enabled server-side ("default" routing) per current API guidance.
        response = client.beta.messages.create(
            model=self.model,
            max_tokens=max(max_tokens, 2000),
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"],
            extra_body={"fallbacks": "default"},
        )
        if response.stop_reason == "refusal":
            return "Critique: the model declined to answer.\nVerdict: FAIL"
        return "".join(b.text for b in response.content if b.type == "text").strip()


@dataclass
class FakeProvider(Provider):
    """Deterministic stand-in so tests and CI never need a model.

    * As the *app*, it returns a canned explanation; roughly a third omit the fix.
    * As the *judge*, it passes answers that contain a code span and fails the rest,
      always in the critique-then-verdict format.
    """

    model: str = "fake-1"
    name: str = "fake"

    def complete(self, system: str, user: str, *, max_tokens: int = 600, temperature: float = 0.2) -> str:
        h = int(hashlib.sha256((system + user).encode()).hexdigest(), 16)
        if "verdict" in system.lower():
            answer = user.split("<answer>")[-1] if "<answer>" in user else user
            ok = "`" in answer
            crit = "The answer names a concrete fix." if ok else "The answer restates the error without a concrete fix."
            return f"Critique: {crit}\nVerdict: {'PASS' if ok else 'FAIL'}"
        m = re.search(r"([A-Z][A-Za-z]+Error|ERESOLVE|EACCES|CONFLICT)", user)
        token = m.group(1) if m else "error"
        if h % 3 == 0:
            return f"This is a {token}. Something went wrong in your code. Try checking it again."
        return f"This is a {token}. The root cause is shown in the last line.\n\n1. Run `the fix`\n2. Re-run your command."


def get_provider(name: str | None = None, model: str | None = None) -> Provider:
    name = (name or os.environ.get("EVAL_LAB_PROVIDER") or "ollama").lower()
    if name == "ollama":
        return OllamaProvider(model=model or DEFAULT_OLLAMA_MODEL)
    if name in ("anthropic", "claude"):
        return AnthropicProvider(model=model or DEFAULT_CLAUDE_MODEL)
    if name == "fake":
        return FakeProvider()
    raise ValueError(f"unknown provider {name!r} (use ollama, anthropic or fake)")
