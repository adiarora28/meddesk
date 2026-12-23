"""The language model behind the answer engine.

Two clients share one interface:
- `MockClient`: canned answers with chosen word probabilities. Use it for
  development, tests and as a demo fallback. No key, no network.
- `HostedClient`: any OpenAI-compatible chat endpoint that returns token
  log-probabilities (`logprobs=true`). Which provider: decided on day 1.
"""

from __future__ import annotations

import hashlib
import math
import time
from dataclasses import dataclass, field
from typing import Protocol

import requests

from .config import Settings

SYSTEM_PROMPT = (
    "You answer short medicine questions from hospital nurses and doctors. "
    "Answer in at most three sentences. If you are not sure, say so."
)


@dataclass
class LLMResponse:
    text: str
    token_logprobs: list[float] = field(default_factory=list)  # one log-probability per generated token
    model: str = ""
    latency_ms: int = 0


class LLMClient(Protocol):
    name: str

    def complete(self, question: str) -> LLMResponse: ...


class LLMError(RuntimeError):
    """Any failure of the model call. The engine turns it into a routed-to-Claire draft."""


class MockClient:
    """Deterministic: the same question always gets the same answer and probabilities.

    Questions containing 'unsure' get low probabilities, so routing can be tested.
    Questions containing 'fail' raise LLMError, so the fail-safe path can be tested.
    """

    name = "mock"

    def complete(self, question: str) -> LLMResponse:
        if "fail" in question.lower():
            raise LLMError("mock failure requested")
        digest = int(hashlib.sha256(question.encode()).hexdigest(), 16)
        unsure = "unsure" in question.lower()
        base = 0.55 if unsure else 0.97
        probs = [max(0.01, min(0.999, base - ((digest >> (i * 4)) % 10) / 100)) for i in range(12)]
        text = (f"[Mock answer] For “{question.strip()[:80]}”: check the product information; "
                "this is a placeholder answer for development.")
        return LLMResponse(text=text, token_logprobs=[math.log(p) for p in probs], model=self.name, latency_ms=5)


class HostedClient:
    """OpenAI-compatible /chat/completions with logprobs. Fill LLM_* settings in secrets."""

    def __init__(self, base_url: str, model: str, api_key: str, timeout_s: float = 20):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout_s = timeout_s
        self.name = model

    def complete(self, question: str) -> LLMResponse:
        start = time.perf_counter()
        try:
            r = requests.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                                 {"role": "user", "content": question}],
                    "temperature": 0,
                    "max_tokens": 200,
                    "logprobs": True,
                },
                timeout=self.timeout_s,
            )
            r.raise_for_status()
            choice = r.json()["choices"][0]
            text = choice["message"]["content"]
            content = (choice.get("logprobs") or {}).get("content") or []
            logprobs = [t["logprob"] for t in content if t.get("logprob") is not None]
        except (requests.RequestException, KeyError, IndexError, ValueError) as e:
            raise LLMError(str(e)) from e
        if not logprobs:
            raise LLMError("provider returned no log-probabilities")
        return LLMResponse(text=text, token_logprobs=logprobs, model=self.model,
                           latency_ms=int((time.perf_counter() - start) * 1000))


def get_client(settings: Settings) -> LLMClient:
    if settings.llm_provider == "hosted":
        if not (settings.llm_base_url and settings.llm_model and settings.llm_api_key):
            raise ValueError("LLM_PROVIDER=hosted needs LLM_BASE_URL, LLM_MODEL and LLM_API_KEY")
        return HostedClient(settings.llm_base_url, settings.llm_model, settings.llm_api_key, settings.llm_timeout_s)
    return MockClient()
