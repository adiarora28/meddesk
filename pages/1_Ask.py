"""Nurse page: ask a question, see my questions and replies (owner: Akhil)."""

import streamlit as st

from meddesk import ui, workflow
from meddesk.schema import Question, Status, Urgency

st.set_page_config(page_title="Ask · MedDesk", page_icon="❓", layout="wide")
ui.require_role("nurse")

st.title("Ask a medicine question")

with st.form("ask", clear_on_submit=True):
    text = st.text_area("Your question", placeholder="e.g. Can this drug be crushed for a patient with a feeding tube?")
    urgency = st.radio("How urgent?", [u.value for u in Urgency], horizontal=True,
                       format_func=lambda v: {"routine": "Routine", "soon": "This shift", "urgent": "Patient waiting"}[v])
    sent = st.form_submit_button("Send")

if sent:
    if len(text.strip()) < 10:
        st.error("Please write the full question (at least 10 characters).")
    else:
        with st.spinner("Checking…"):
            out = workflow.ask(ui.repo(), ui.client(), ui.topic_guard(),
                               Question(asker=st.session_state["name"], ward=st.session_state.get("ward", ""),
                                        urgency=Urgency(urgency), text=text.strip()))
        if out.reply:
            st.success("Answer")
            st.write(out.reply)
            st.caption(ui.REASON_TEXT[out.route.reason.value] + ". Check with the pharmacist if anything seems wrong.")
        else:
            st.info("Sent to the pharmacist. The reply will appear below.")
            st.caption(ui.REASON_TEXT[out.route.reason.value])

st.subheader("My questions")
history = ui.repo().questions_for_asker(st.session_state["name"])
if not history:
    st.caption("No questions yet.")
for item in history:
    q = item["question"]
    with st.expander(f"{q.asked_at:%d %b %H:%M} · {ui.STATUS_TEXT[q.status.value]} · {q.text[:70]}"):
        st.write(q.text)
        if item["reply"]:
            st.markdown("**Reply**")
            st.write(item["reply"])
        elif q.status == Status.WAITING:
            st.caption("Waiting for the pharmacist.")
        # TODO (B3, backlog): "Ask Claire to check" button on automatic answers
        #   -> ui.repo().send_to_pharmacist(q.id, RouteReason.NURSE_REQUEST)
