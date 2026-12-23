"""Core feature 2 · Topic guard and routing (owner: Aditya).

Decides, for each draft, whether MedDesk answers now or sends the question to
Claire. The order of the checks is the safety policy:

1. the model failed            -> Claire (model_error)
2. no approved cut-off yet     -> Claire (shadow_mode, A3)
3. the topic looks new         -> Claire (new_topic)
4. uncertainty <= cut-off      -> answer now (confident)
5. otherwise                   -> Claire (unsure)

Starting topic score: 1 - highest TF-IDF similarity to the questions the
cut-off was set on (0 = seen before, 1 = never seen). Planned upgrade: the
domain classifier from Task 2.
"""

from __future__ import annotations

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .schema import Cutoff, Draft, Route, RouteReason


class TopicGuard:
    def __init__(self, new_topic_threshold: float = 0.8):
        self.new_topic_threshold = new_topic_threshold
        self._vec: TfidfVectorizer | None = None
        self._ref = None

    def fit(self, reference_questions: list[str]) -> "TopicGuard":
        if reference_questions:
            self._vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
            self._ref = self._vec.fit_transform(reference_questions)
        return self

    def topic_score(self, question_text: str) -> float:
        """0 = very familiar topic, 1 = completely new. No reference set -> 1."""
        if self._vec is None:
            return 1.0
        sims = cosine_similarity(self._vec.transform([question_text]), self._ref)[0]
        return float(1.0 - sims.max())

    def is_new_topic(self, question_text: str) -> tuple[bool, float]:
        score = self.topic_score(question_text)
        return score > self.new_topic_threshold, score


def route(draft: Draft, topic_new: bool, topic_score: float | None, cutoff: Cutoff | None) -> Route:
    if draft.error:
        return Route(answer_now=False, reason=RouteReason.MODEL_ERROR, topic_score=topic_score)
    if cutoff is None:
        return Route(answer_now=False, reason=RouteReason.SHADOW_MODE, topic_score=topic_score)
    if topic_new:
        return Route(answer_now=False, reason=RouteReason.NEW_TOPIC, topic_score=topic_score, cutoff=cutoff.value)
    if draft.uncertainty <= cutoff.value:
        return Route(answer_now=True, reason=RouteReason.CONFIDENT, topic_score=topic_score, cutoff=cutoff.value)
    return Route(answer_now=False, reason=RouteReason.UNSURE, topic_score=topic_score, cutoff=cutoff.value)
