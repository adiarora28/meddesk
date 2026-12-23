"""Core feature 1 · Answer engine (owner: Akhil).

Turns a question into a draft answer and an uncertainty score.

Starting version: uncertainty = 1 - (geometric mean of the word probabilities),
the "token probability" score from Task 1. Ideas to improve: length
normalisation, the minimum word probability, a better prompt.
"""

from __future__ import annotations

import math

from .llm import LLMClient, LLMError
from .schema import Draft, Question


def uncertainty_from_logprobs(token_logprobs: list[float]) -> float:
    """1 - exp(mean log-probability): 0 when every word is certain, near 1 when unsure."""
    if not token_logprobs:
        return 1.0
    mean = sum(token_logprobs) / len(token_logprobs)
    return float(min(1.0, max(0.0, 1.0 - math.exp(mean))))


def draft(client: LLMClient, question: Question) -> Draft:
    """Never raises: a failed call returns a draft with `error` set and uncertainty 1."""
    try:
        resp = client.complete(question.text)
    except LLMError as e:
        return Draft(question_id=question.id, answer="", uncertainty=1.0, model=client.name, error=str(e))
    return Draft(
        question_id=question.id,
        answer=resp.text.strip(),
        uncertainty=uncertainty_from_logprobs(resp.token_logprobs),
        model=resp.model,
        latency_ms=resp.latency_ms,
    )
