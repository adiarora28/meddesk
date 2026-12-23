"""Pharmacist page: the review queue (owner: Shivam)."""

import streamlit as st

from meddesk import review, ui
from meddesk.schema import Action

st.set_page_config(page_title="Queue · MedDesk", page_icon="📥", layout="wide")
ui.require_role("pharmacist")

st.title("Review queue")
items = review.sort_queue(ui.repo().waiting_questions())
st.caption(f"{len(items)} question(s) waiting. Urgent first, then the longest wait.")
if not items:
    st.success("Nothing waiting.")

LABEL = {"urgent": "🔴 Patient waiting", "soon": "🟠 This shift", "routine": "Routine"}

for it in items:
    q, d = it["question"], it["draft"]
    with st.container(border=True):
        st.markdown(f"**{LABEL[q.urgency.value]}** · {q.asker}{', ' + q.ward if q.ward else ''} · {q.asked_at:%d %b %H:%M}")
        st.write(q.text)
        st.caption("Why it is here: " + ui.REASON_TEXT.get(it["reason"] or "", "unknown"))
        draft_text = d.answer if d and not d.error else ""
        answer = st.text_area("Answer to send", value=draft_text, key=f"ans-{q.id}",
                              help="Edit the model's draft, or write your own.")
        correct = st.checkbox("The model's draft was medically correct", value=bool(draft_text), key=f"ok-{q.id}",
                              disabled=not draft_text)
        c1, c2, c3 = st.columns(3)
        try:
            if c1.button("Send as is", key=f"acc-{q.id}", disabled=not draft_text or answer != draft_text):
                review.decide(ui.repo(), q.id, Action.ACCEPT, answer, draft_correct=correct)
                st.rerun()
            if c2.button("Send my edit", key=f"edit-{q.id}", type="primary"):
                review.decide(ui.repo(), q.id, Action.EDIT, answer, draft_correct=correct if draft_text else False)
                st.rerun()
            if c3.button("Ask them to call", key=f"rej-{q.id}"):
                review.decide(ui.repo(), q.id, Action.REJECT)
                st.rerun()
        except ValueError as e:
            st.error(str(e))
