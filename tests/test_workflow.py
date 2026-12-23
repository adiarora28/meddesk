"""End to end on SQLite with the mock model: ask -> route -> review -> reply -> reuse."""

from datetime import timedelta

from meddesk import alerts, review, workflow
from meddesk.guard import TopicGuard
from meddesk.schema import Action, Cutoff, Question, RouteReason, Status, Urgency, now


def ask(repo, client, text, guard=None, urgency=Urgency.ROUTINE):
    return workflow.ask(repo, client, guard or TopicGuard(), Question(asker="Nurse A", ward="5B", urgency=urgency, text=text))


def test_shadow_mode_sends_everything_to_pharmacist(repo, client):
    out = ask(repo, client, "Can amoxicillin capsules be opened?")
    assert out.reply is None and out.route.reason == RouteReason.SHADOW_MODE
    assert out.question.status == Status.WAITING


def test_full_loop_with_reuse(repo, client):
    q = ask(repo, client, "Can amoxicillin capsules be opened?").question
    queue = review.sort_queue(repo.waiting_questions())
    assert queue[0]["question"].id == q.id and queue[0]["draft"] is not None

    review.decide(repo, q.id, Action.EDIT, "Yes; mix the contents with a little water.", draft_correct=False)
    hist = repo.questions_for_asker("Nurse A")
    assert hist[0]["question"].status == Status.ANSWERED_VERIFIED
    assert hist[0]["reply"].startswith("Yes")

    again = ask(repo, client, "Can amoxicillin capsules be opened?")
    assert again.route.reason == RouteReason.REUSED and again.reply.startswith("Yes")


def test_confident_answer_after_cutoff_approved(repo, client):
    review.decide(repo, ask(repo, client, "Can amoxicillin capsules be opened?").question.id,
                  Action.ACCEPT, "ok", draft_correct=True)
    c = repo.save_cutoff(Cutoff(value=0.2, target=0.1, delta=0.05, n_used=1000, coverage=0.5))
    repo.approve_cutoff(c.id)
    guard = TopicGuard().fit([v["text"] for v in repo.verified_answers()])
    out = ask(repo, client, "Can amoxicillin capsules be opened for children?", guard)
    assert out.route.reason == RouteReason.CONFIDENT and out.reply


def test_model_error_goes_to_queue(repo, client):
    c = repo.save_cutoff(Cutoff(value=0.9, target=0.1, delta=0.05, n_used=1000, coverage=0.9))
    repo.approve_cutoff(c.id)
    assert ask(repo, client, "please fail now").route.reason == RouteReason.MODEL_ERROR


def test_urgent_first(repo, client):
    ask(repo, client, "Routine question about storage of insulin pens")
    ask(repo, client, "Urgent question about a missed anticoagulant dose", urgency=Urgency.URGENT)
    assert review.sort_queue(repo.waiting_questions())[0]["question"].urgency == Urgency.URGENT


def test_new_topic_alert(repo, client):
    c = repo.save_cutoff(Cutoff(value=0.5, target=0.1, delta=0.05, n_used=1000, coverage=0.5))
    repo.approve_cutoff(c.id)
    guard = TopicGuard().fit(["Can amoxicillin capsules be opened?"])
    for t in ["Lecanemab infusion storage?", "Lecanemab dose after a missed infusion?", "Lecanemab and MRI monitoring?"]:
        ask(repo, client, t, guard)
    found = alerts.scan(repo.questions_since(now() - timedelta(days=7), RouteReason.NEW_TOPIC))
    assert found and found[0].topic == "lecanemab" and found[0].count == 3
