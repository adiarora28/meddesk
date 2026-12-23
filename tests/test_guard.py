from meddesk.guard import TopicGuard, route
from meddesk.schema import Cutoff, Draft, RouteReason

CUT = Cutoff(value=0.2, target=0.1, delta=0.05, n_used=1000, coverage=0.4)


def test_safety_order():
    ok = Draft(answer="x", uncertainty=0.05)
    assert route(Draft(error="down"), False, 0.0, CUT).reason == RouteReason.MODEL_ERROR
    assert route(ok, False, 0.0, None).reason == RouteReason.SHADOW_MODE
    assert route(ok, True, 0.9, CUT).reason == RouteReason.NEW_TOPIC
    r = route(ok, False, 0.1, CUT)
    assert r.answer_now and r.reason == RouteReason.CONFIDENT
    assert route(Draft(answer="x", uncertainty=0.5), False, 0.1, CUT).reason == RouteReason.UNSURE


def test_topic_guard_familiar_vs_new():
    g = TopicGuard().fit(["Can amoxicillin capsules be opened?", "Maximum daily dose of amoxicillin in adults?"])
    new, _ = g.is_new_topic("How should a new monoclonal antibody infusion be stored?")
    familiar, _ = g.is_new_topic("Can amoxicillin capsules be opened and mixed with food?")
    assert new and not familiar


def test_empty_guard_treats_everything_as_new():
    assert TopicGuard().is_new_topic("anything")[0]
