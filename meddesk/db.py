"""Database tables and the only functions that touch them.

Pages and feature modules never write SQL: they call a `Repository` method.
The same code runs on SQLite (local, tests) and Postgres (Supabase, deployed).
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from .schema import (
    Action,
    Alert,
    Cutoff,
    Decision,
    Draft,
    Question,
    Route,
    RouteReason,
    Status,
    Urgency,
)


class Base(DeclarativeBase):
    pass


def _utc(dt: datetime | None) -> datetime | None:
    """SQLite drops time zones; put UTC back so comparisons work everywhere."""
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class QuestionRow(Base):
    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    asker: Mapped[str] = mapped_column(String(120))
    ward: Mapped[str] = mapped_column(String(120), default="")
    urgency: Mapped[str] = mapped_column(String(20))
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(40), index=True)
    route_reason: Mapped[str | None] = mapped_column(String(40), nullable=True)
    topic_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    cutoff_used: Mapped[float | None] = mapped_column(Float, nullable=True)
    reply: Mapped[str | None] = mapped_column(Text, nullable=True)  # what the nurse sees


class DraftRow(Base):
    __tablename__ = "drafts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), index=True)
    answer: Mapped[str] = mapped_column(Text, default="")
    uncertainty: Mapped[float] = mapped_column(Float)
    model: Mapped[str] = mapped_column(String(120), default="")
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


class DecisionRow(Base):
    __tablename__ = "decisions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), index=True)
    action: Mapped[str] = mapped_column(String(20))
    final_answer: Mapped[str] = mapped_column(Text, default="")
    draft_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class CutoffRow(Base):
    __tablename__ = "cutoffs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    value: Mapped[float] = mapped_column(Float)
    target: Mapped[float] = mapped_column(Float)
    delta: Mapped[float] = mapped_column(Float)
    n_used: Mapped[int] = mapped_column(Integer)
    coverage: Mapped[float] = mapped_column(Float)
    proposed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AlertRow(Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic: Mapped[str] = mapped_column(String(200))
    count: Mapped[int] = mapped_column(Integer)
    example_ids: Mapped[list] = mapped_column(JSON, default=list)
    raised_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="open")


def _question(row: QuestionRow) -> Question:
    return Question(
        id=row.id, asked_at=_utc(row.asked_at), asker=row.asker, ward=row.ward,
        urgency=Urgency(row.urgency), text=row.text, status=Status(row.status),
    )


def _cutoff(row: CutoffRow) -> Cutoff:
    return Cutoff(
        id=row.id, value=row.value, target=row.target, delta=row.delta, n_used=row.n_used,
        coverage=row.coverage, proposed_at=_utc(row.proposed_at), approved_at=_utc(row.approved_at),
    )


class Repository:
    """All reads and writes. One instance per app, shared by the pages."""

    def __init__(self, database_url: str):
        kwargs = {"connect_args": {"check_same_thread": False}} if database_url.startswith("sqlite") else {"pool_pre_ping": True}
        self.engine = create_engine(database_url, **kwargs)
        Base.metadata.create_all(self.engine)
        self._session = sessionmaker(self.engine, expire_on_commit=False)

    def session(self) -> Session:
        return self._session()

    # ---- questions ---------------------------------------------------------
    def add_question(self, q: Question) -> Question:
        with self.session() as s, s.begin():
            row = QuestionRow(asked_at=q.asked_at, asker=q.asker, ward=q.ward,
                              urgency=q.urgency.value, text=q.text, status=q.status.value)
            s.add(row)
            s.flush()
            return _question(row)

    def get_question(self, question_id: int) -> Question | None:
        with self.session() as s:
            row = s.get(QuestionRow, question_id)
            return _question(row) if row else None

    def questions_for_asker(self, asker: str) -> list[dict]:
        """The nurse's history, newest first, with the reply she sees."""
        with self.session() as s:
            rows = s.scalars(select(QuestionRow).where(QuestionRow.asker == asker)
                             .order_by(QuestionRow.asked_at.desc())).all()
            return [{"question": _question(r), "reply": r.reply, "reason": r.route_reason} for r in rows]

    def apply_route(self, question_id: int, route: Route, reply: str | None) -> None:
        with self.session() as s, s.begin():
            row = s.get(QuestionRow, question_id)
            row.route_reason = route.reason.value
            row.topic_score = route.topic_score
            row.cutoff_used = route.cutoff
            if route.answer_now:
                row.status = (Status.ANSWERED_REUSED if route.reason == RouteReason.REUSED
                              else Status.ANSWERED_AUTO).value
                row.reply = reply
            else:
                row.status = Status.WAITING.value

    def send_to_pharmacist(self, question_id: int, reason: RouteReason) -> None:
        """B3 'Ask Claire to check', or any manual escalation."""
        with self.session() as s, s.begin():
            row = s.get(QuestionRow, question_id)
            row.status = Status.WAITING.value
            row.route_reason = reason.value

    def waiting_questions(self) -> list[dict]:
        """Everything in Claire's queue, with its latest draft (unsorted: review.py sorts)."""
        with self.session() as s:
            rows = s.scalars(select(QuestionRow).where(QuestionRow.status == Status.WAITING.value)).all()
            out = []
            for r in rows:
                d = s.scalars(select(DraftRow).where(DraftRow.question_id == r.id)
                              .order_by(DraftRow.id.desc())).first()
                out.append({"question": _question(r), "reason": r.route_reason, "topic_score": r.topic_score,
                            "draft": Draft(question_id=r.id, answer=d.answer, uncertainty=d.uncertainty,
                                           model=d.model, latency_ms=d.latency_ms, error=d.error) if d else None})
            return out

    def questions_since(self, since: datetime, reason: RouteReason | None = None) -> list[Question]:
        with self.session() as s:
            q = select(QuestionRow).where(QuestionRow.asked_at >= since)
            if reason is not None:
                q = q.where(QuestionRow.route_reason == reason.value)
            return [_question(r) for r in s.scalars(q).all()]

    # ---- drafts ------------------------------------------------------------
    def save_draft(self, d: Draft) -> None:
        with self.session() as s, s.begin():
            s.add(DraftRow(question_id=d.question_id, answer=d.answer, uncertainty=d.uncertainty,
                           model=d.model, latency_ms=d.latency_ms, error=d.error))

    # ---- decisions ---------------------------------------------------------
    def save_decision(self, dec: Decision) -> None:
        with self.session() as s, s.begin():
            s.add(DecisionRow(question_id=dec.question_id, action=dec.action.value, final_answer=dec.final_answer,
                              draft_correct=dec.draft_correct, decided_at=dec.decided_at))
            row = s.get(QuestionRow, dec.question_id)
            if dec.action == Action.REJECT:
                row.status = Status.REJECTED.value
                row.reply = dec.final_answer or "The pharmacist could not answer in writing. Please call the pharmacy."
            else:
                row.status = Status.ANSWERED_VERIFIED.value
                row.reply = dec.final_answer

    def verified_answers(self) -> list[dict]:
        """Questions Claire answered, for A1 (reuse) and the topic guard's reference set."""
        with self.session() as s:
            rows = s.execute(select(QuestionRow, DecisionRow).join(DecisionRow, DecisionRow.question_id == QuestionRow.id)
                             .where(DecisionRow.action != Action.REJECT.value)).all()
            return [{"question_id": q.id, "text": q.text, "answer": d.final_answer} for q, d in rows]

    def calibration_pairs(self) -> list[tuple[float, bool]]:
        """(uncertainty of the draft, draft was wrong) for every labelled decision: A3's input."""
        with self.session() as s:
            rows = s.execute(select(DraftRow.uncertainty, DecisionRow.draft_correct)
                             .join(DecisionRow, DecisionRow.question_id == DraftRow.question_id)
                             .where(DecisionRow.draft_correct.is_not(None))).all()
            return [(float(u), not bool(ok)) for u, ok in rows]

    # ---- cut-offs ----------------------------------------------------------
    def save_cutoff(self, c: Cutoff) -> Cutoff:
        with self.session() as s, s.begin():
            row = CutoffRow(value=c.value, target=c.target, delta=c.delta, n_used=c.n_used,
                            coverage=c.coverage, proposed_at=c.proposed_at, approved_at=c.approved_at)
            s.add(row)
            s.flush()
            return _cutoff(row)

    def approve_cutoff(self, cutoff_id: int) -> None:
        with self.session() as s, s.begin():
            s.get(CutoffRow, cutoff_id).approved_at = datetime.now(timezone.utc)

    def active_cutoff(self) -> Cutoff | None:
        """The most recently approved cut-off; None means shadow mode."""
        with self.session() as s:
            row = s.scalars(select(CutoffRow).where(CutoffRow.approved_at.is_not(None))
                            .order_by(CutoffRow.approved_at.desc())).first()
            return _cutoff(row) if row else None

    def cutoffs(self) -> list[Cutoff]:
        with self.session() as s:
            return [_cutoff(r) for r in s.scalars(select(CutoffRow).order_by(CutoffRow.proposed_at.desc())).all()]

    # ---- alerts ------------------------------------------------------------
    def save_alert(self, a: Alert) -> None:
        with self.session() as s, s.begin():
            s.add(AlertRow(topic=a.topic, count=a.count, example_ids=a.example_ids,
                           raised_at=a.raised_at, status=a.status))

    def open_alerts(self) -> list[Alert]:
        with self.session() as s:
            rows = s.scalars(select(AlertRow).where(AlertRow.status == "open").order_by(AlertRow.raised_at.desc())).all()
            return [Alert(id=r.id, topic=r.topic, count=r.count, example_ids=list(r.example_ids or []),
                          raised_at=_utc(r.raised_at), status=r.status) for r in rows]

    def set_alert_status(self, alert_id: int, status: str) -> None:
        with self.session() as s, s.begin():
            s.get(AlertRow, alert_id).status = status
