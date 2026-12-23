"""Core feature 3 · Review queue and verified answers (owner: Shivam).

Orders Claire's queue and records her decisions. Each decision also says
whether the model's draft was right: that label is what A3 learns from.
"""

from __future__ import annotations

from .db import Repository
from .schema import URGENCY_RANK, Action, Decision


def sort_queue(items: list[dict]) -> list[dict]:
    """Urgent first, then the question that has waited longest."""
    return sorted(items, key=lambda it: (URGENCY_RANK[it["question"].urgency], it["question"].asked_at))


def decide(repo: Repository, question_id: int, action: Action, final_answer: str = "",
           draft_correct: bool | None = None) -> Decision:
    """Accept keeps the draft; edit replaces it; reject sends the nurse to the phone.

    `draft_correct` defaults to True for accept and False for edit; Claire can
    override it in the page (a light rewording is still a correct draft).
    """
    if action == Action.REJECT:
        draft_correct = None
    elif draft_correct is None:
        draft_correct = action == Action.ACCEPT
    if action != Action.REJECT and not final_answer.strip():
        raise ValueError("An accepted or edited answer cannot be empty.")
    decision = Decision(question_id=question_id, action=action, final_answer=final_answer.strip(),
                        draft_correct=draft_correct)
    repo.save_decision(decision)
    return decision
