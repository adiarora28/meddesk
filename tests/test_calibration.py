import random

from meddesk.calibration import clopper_pearson_upper, coin_cutoff


def test_clopper_pearson():
    assert clopper_pearson_upper(0, 0, 0.05) == 1.0
    assert clopper_pearson_upper(10, 10, 0.05) == 1.0
    ub = clopper_pearson_upper(5, 100, 0.05)
    assert 0.05 < ub < 0.11  # above the observed 5%, but not by much


def test_too_few_labels_gives_no_cutoff():
    assert coin_cutoff([(0.1, False)] * 10, target=0.1, delta=0.05) is None


def test_cutoff_respects_target_on_synthetic_data():
    rng = random.Random(0)
    pairs = []
    for _ in range(2000):
        u = rng.random()
        pairs.append((u, rng.random() < 0.6 * u))  # error rate grows with uncertainty
    c = coin_cutoff(pairs, target=0.1, delta=0.05)
    assert c is not None and 0 < c.coverage < 1
    answered = [w for u, w in pairs if u <= c.value]
    assert sum(answered) / len(answered) <= 0.1


def test_all_wrong_gives_no_cutoff():
    assert coin_cutoff([(i / 100, True) for i in range(100)], target=0.1, delta=0.05) is None
