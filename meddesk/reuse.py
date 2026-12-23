"""Additional feature A1 · Reuse of verified answers (owner: Akhil).

Before calling the model, look for a question Claire already answered that
means the same thing. If one is close enough, the nurse gets Claire's answer.

Starting version: TF-IDF cosine similarity with a strict threshold. Planned
upgrade: sentence embeddings (MiniLM). Check the deployed app's memory first:
sentence-transformers pulls in PyTorch.
"""

from __future__ import annotations

from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class Match:
    question_id: int
    text: str
    answer: str
    similarity: float


def find(question_text: str, verified: list[dict], min_similarity: float = 0.85) -> Match | None:
    """`verified` rows come from Repository.verified_answers()."""
    if not verified:
        return None
    texts = [v["text"] for v in verified]
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True).fit(texts + [question_text])
    sims = cosine_similarity(vec.transform([question_text]), vec.transform(texts))[0]
    best = int(sims.argmax())
    if sims[best] < min_similarity:
        return None
    v = verified[best]
    return Match(question_id=v["question_id"], text=v["text"], answer=v["answer"], similarity=float(sims[best]))
