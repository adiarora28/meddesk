"""The end-to-end flow for one question (shared: Akhil and Aditya integrate here).

nurse asks -> A1 reuse? -> answer engine -> topic guard -> answer now or queue
"""

from __future__ import annotations

from dataclasses import dataclass

from . import engine, guard, reuse
from .db import Repository
from .llm import LLMClient
from .schema import Draft, Question, Route, RouteReason


@dataclass
class Outcome:
    question: Question
    route: Route
    reply: str | None  # shown to the nurse now; None = waiting for Claire


def ask(repo: Repository, client: LLMClient, topic_guard: guard.TopicGuard, question: Question) -> Outcome:
    q = repo.add_question(question)

    match = reuse.find(q.text, repo.verified_answers())
    if match is not None:
        r = Route(answer_now=True, reason=RouteReason.REUSED, topic_score=0.0)
        repo.save_draft(Draft(question_id=q.id, answer=match.answer, uncertainty=0.0, model="reuse"))
        repo.apply_route(q.id, r, match.answer)
        return Outcome(repo.get_question(q.id), r, match.answer)

    d = engine.draft(client, q)
    repo.save_draft(d)
    is_new, score = topic_guard.is_new_topic(q.text)
    r = guard.route(d, is_new, score, repo.active_cutoff())
    reply = d.answer if r.answer_now else None
    repo.apply_route(q.id, r, reply)
    return Outcome(repo.get_question(q.id), r, reply)
