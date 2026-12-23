"""Fill a database with demo data so every page has something to show.

    python scripts/seed_demo.py                       # synthetic past decisions
    python scripts/seed_demo.py --pairs my_pairs.csv  # real (uncertainty, wrong) pairs

The synthetic past decisions are DEMO DATA, not real pharmacist decisions:
they exist so A3 can leave shadow mode in a demo. With --pairs, use the
labelled answers from our modeling-phase cache (columns: uncertainty, wrong).
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from meddesk.config import load_settings  # noqa: E402
from meddesk.db import Repository  # noqa: E402
from meddesk.schema import Action, Decision, Draft, Question, Urgency  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"


def synthetic_pairs(n: int, seed: int = 0) -> list[tuple[float, bool]]:
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        u = rng.betavariate(1.2, 3.0)            # most drafts fairly sure
        out.append((u, rng.random() < 0.7 * u))  # wrong more often when unsure
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--pairs", type=Path, help="CSV with columns uncertainty,wrong")
    p.add_argument("--n", type=int, default=1200)
    args = p.parse_args()

    repo = Repository(load_settings().database_url)
    if args.pairs:
        with args.pairs.open() as f:
            pairs = [(float(r["uncertainty"]), r["wrong"].strip().lower() in {"1", "true", "yes"}) for r in csv.DictReader(f)]
    else:
        pairs = synthetic_pairs(args.n)

    # Past questions answered by Claire: the reference set for the guard and for A1.
    with (DATA / "demo_questions.csv").open() as f:
        demo = list(csv.DictReader(f))
    for row in demo:
        q = repo.add_question(Question(asker="Demo nurse", ward=row["ward"], urgency=Urgency(row["urgency"]), text=row["question"]))
        repo.save_draft(Draft(question_id=q.id, answer=row["answer"], uncertainty=0.1, model="seed"))
        repo.save_decision(Decision(question_id=q.id, action=Action.ACCEPT, final_answer=row["answer"], draft_correct=True))

    # Labelled history for A3 (demo data).
    for i, (u, wrong) in enumerate(pairs):
        q = repo.add_question(Question(asker="History", text=f"[demo history #{i}]"))
        repo.save_draft(Draft(question_id=q.id, answer="[demo]", uncertainty=u, model="seed"))
        repo.save_decision(Decision(question_id=q.id, action=Action.EDIT if wrong else Action.ACCEPT,
                                    final_answer="[demo]", draft_correct=not wrong))
    print(f"Seeded {len(demo)} demo questions and {len(pairs)} labelled decisions.")


if __name__ == "__main__":
    main()
