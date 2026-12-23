import math

from meddesk import engine
from meddesk.schema import Question


def test_uncertainty_bounds():
    assert engine.uncertainty_from_logprobs([]) == 1.0
    assert engine.uncertainty_from_logprobs([0.0, 0.0]) == 0.0
    assert 0.49 < engine.uncertainty_from_logprobs([math.log(0.5)] * 5) < 0.51


def test_unsure_question_scores_higher(client):
    sure = engine.draft(client, Question(asker="n", text="Can amoxicillin be taken with food?"))
    unsure = engine.draft(client, Question(asker="n", text="unsure: rare interaction question"))
    assert sure.uncertainty < unsure.uncertainty


def test_model_failure_never_raises(client):
    d = engine.draft(client, Question(asker="n", text="please fail"))
    assert d.error and d.uncertainty == 1.0 and d.answer == ""
