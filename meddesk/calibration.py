"""Additional feature A3 · Recalibration with a safe start (owner: Shivam).

Until Claire has labelled enough drafts, MedDesk is in shadow mode: every
question goes to her. Then COIN proposes a cut-off on the uncertainty score
such that, with probability at least 1 - delta, the error among automatic
answers stays under the target. Claire approves it before it is used.

Method (as in our Task 3): scan thresholds from the most certain upwards,
starting once `min_answered` drafts would be answered; keep a threshold while
the Clopper-Pearson upper bound on its error stays under the target; stop at
the first failure (fixed-sequence testing).
"""

from __future__ import annotations

from scipy.stats import beta

from .schema import Cutoff


def clopper_pearson_upper(errors: int, n: int, delta: float) -> float:
    """One-sided (1 - delta) upper bound on an error rate from `errors` out of `n`."""
    if n == 0:
        return 1.0
    if errors >= n:
        return 1.0
    return float(beta.ppf(1 - delta, errors + 1, n - errors))


def coin_cutoff(pairs: list[tuple[float, bool]], target: float, delta: float,
                min_answered: int = 50) -> Cutoff | None:
    """`pairs` = (uncertainty, draft_was_wrong). Returns None when no threshold passes."""
    if len(pairs) < min_answered:
        return None
    ordered = sorted(pairs, key=lambda p: p[0])
    best: tuple[float, int] | None = None
    errors = 0
    for i, (u, wrong) in enumerate(ordered, start=1):
        errors += int(wrong)
        # only test at the last draft of a tie, so a threshold answers all equal scores
        if i < len(ordered) and ordered[i][0] == u:
            continue
        if i < min_answered:
            continue
        if clopper_pearson_upper(errors, i, delta) <= target:
            best = (u, i)
        else:
            break
    if best is None:
        return None
    value, answered = best
    return Cutoff(value=value, target=target, delta=delta, n_used=len(pairs), coverage=answered / len(pairs))


def in_shadow_mode(n_labelled: int, min_calibration: int) -> bool:
    return n_labelled < min_calibration
