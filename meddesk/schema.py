"""The shared record every feature reads and writes.

This file is the team's contract. Change it only by pull request, with all
three of us reviewing, because every module depends on it.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


def now() -> datetime:
    return datetime.now(timezone.utc)


class Urgency(str, Enum):
    ROUTINE = "routine"
    SOON = "soon"          # needed within the shift
    URGENT = "urgent"      # a patient is waiting


URGENCY_RANK = {Urgency.URGENT: 0, Urgency.SOON: 1, Urgency.ROUTINE: 2}


class Status(str, Enum):
    NEW = "new"
    ANSWERED_AUTO = "answered_auto"          # MedDesk answered on its own
    ANSWERED_REUSED = "answered_reused"      # A1: Claire's saved answer reused
    WAITING = "waiting_for_pharmacist"       # in Claire's queue
    ANSWERED_VERIFIED = "answered_verified"  # Claire accepted or edited the draft
    REJECTED = "rejected"                    # Claire could not answer; nurse told to call


class RouteReason(str, Enum):
    CONFIDENT = "confident"          # familiar topic and uncertainty under the cut-off
    REUSED = "reused"                # A1 found the same verified question
    UNSURE = "unsure"                # uncertainty above the cut-off
    NEW_TOPIC = "new_topic"          # topic guard: unlike the calibration questions
    SHADOW_MODE = "shadow_mode"      # A3: no approved cut-off yet
    MODEL_ERROR = "model_error"      # the model failed; never answer automatically
    NURSE_REQUEST = "nurse_request"  # B3: "Ask Claire to check"


class Action(str, Enum):
    ACCEPT = "accept"
    EDIT = "edit"
    REJECT = "reject"


class Question(BaseModel):
    id: int | None = None
    asked_at: datetime = Field(default_factory=now)
    asker: str
    ward: str = ""
    urgency: Urgency = Urgency.ROUTINE
    text: str
    status: Status = Status.NEW


class Draft(BaseModel):
    question_id: int | None = None
    answer: str = ""
    uncertainty: float = 1.0          # 0 = sure, 1 = unsure (1 - certainty)
    model: str = ""
    latency_ms: int = 0
    error: str | None = None          # set when the model call failed


class Route(BaseModel):
    answer_now: bool
    reason: RouteReason
    topic_score: float | None = None  # guard: how unfamiliar the topic is, 0..1
    cutoff: float | None = None       # the uncertainty cut-off used


class Decision(BaseModel):
    question_id: int
    action: Action
    final_answer: str = ""
    draft_correct: bool | None = None  # label for A3; None when rejected
    decided_at: datetime = Field(default_factory=now)


class Cutoff(BaseModel):
    id: int | None = None
    value: float              # answer automatically when uncertainty <= value
    target: float
    delta: float
    n_used: int               # verified answers used to set it
    coverage: float           # share of those it would answer automatically
    proposed_at: datetime = Field(default_factory=now)
    approved_at: datetime | None = None


class Alert(BaseModel):
    id: int | None = None
    topic: str
    count: int
    example_ids: list[int] = []
    raised_at: datetime = Field(default_factory=now)
    status: str = "open"      # open | dismissed | handled
