"""Additional feature A2 · New-topic alert (owner: Aditya).

Looks at recent questions the topic guard flagged as new, groups them by
topic, and raises an alert when one topic keeps coming up.

Starting version: give each question the word it shares with the most other
flagged questions, then group by that word. Planned upgrade: cluster
embeddings, ignore generic words (dose, patient), show a readable topic name.
"""

from __future__ import annotations

from collections import defaultdict

from sklearn.feature_extraction.text import CountVectorizer

from .schema import Alert, Question


def scan(new_topic_questions: list[Question], min_count: int = 3) -> list[Alert]:
    if len(new_topic_questions) < min_count:
        return []
    texts = [q.text for q in new_topic_questions]
    vec = CountVectorizer(stop_words="english", binary=True)
    try:
        X = vec.fit_transform(texts)
    except ValueError:  # only stop words
        return []
    terms = vec.get_feature_names_out()
    doc_freq = X.sum(axis=0).A1  # how many flagged questions use each word
    groups: dict[str, list[int]] = defaultdict(list)
    for i, q in enumerate(new_topic_questions):
        cols = X.getrow(i).indices
        if len(cols) == 0:
            continue
        top = max(cols, key=lambda c: (doc_freq[c], terms[c]))
        groups[terms[top]].append(q.id)
    return [Alert(topic=t, count=len(ids), example_ids=ids[:5])
            for t, ids in sorted(groups.items(), key=lambda kv: -len(kv[1])) if len(ids) >= min_count]
