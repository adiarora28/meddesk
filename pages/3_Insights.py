"""Pharmacist page: new-topic alerts (A2, Aditya) and the cut-off (A3, Shivam)."""

from datetime import datetime, timedelta, timezone

import streamlit as st

from meddesk import alerts, calibration, ui
from meddesk.schema import RouteReason

st.set_page_config(page_title="Insights · MedDesk", page_icon="📈", layout="wide")
ui.require_role("pharmacist")
repo, cfg = ui.repo(), ui.settings()

st.title("Alerts and cut-off")

# ---- A3: cut-off --------------------------------------------------------------
st.header("Automatic answers")
pairs = repo.calibration_pairs()
active = repo.active_cutoff()
if active is None and len(pairs) < cfg.min_calibration:
    st.info(f"Learning phase: every question comes to you. {len(pairs)} of {cfg.min_calibration} "
            "checked answers collected before MedDesk can propose a safe cut-off.")
    st.progress(len(pairs) / cfg.min_calibration)
elif active is None:
    st.info(f"Every question still comes to you, but {len(pairs)} checked answers are enough "
            "for MedDesk to propose a cut-off.")
else:
    st.success(f"Active since {active.approved_at:%d %b}: MedDesk answers on its own when it is at least "
               f"{1 - active.value:.0%} sure. On past questions this would answer {active.coverage:.0%} of them, "
               f"keeping wrong answers under {active.target:.0%}.")

if calibration.in_shadow_mode(len(pairs), cfg.min_calibration):
    st.caption("Proposals open once enough answers are checked.")
elif st.button("Propose a new cut-off from your decisions"):
    proposal = calibration.coin_cutoff(pairs, cfg.target_error, cfg.delta)
    if proposal is None:
        st.warning(f"No cut-off keeps wrong answers under {cfg.target_error:.0%} yet. Everything keeps coming to you.")
    else:
        st.session_state["proposal"] = repo.save_cutoff(proposal)

proposal = st.session_state.get("proposal")
if proposal is not None:
    st.write(f"Proposal: MedDesk would answer **{proposal.coverage:.0%}** of questions on its own, "
             f"with at most {proposal.target:.0%} wrong (checked on {proposal.n_used} of your decisions).")
    if st.button("Approve this cut-off", type="primary"):
        repo.approve_cutoff(proposal.id)
        del st.session_state["proposal"]
        st.rerun()

# ---- A2: new-topic alerts -----------------------------------------------------
st.header("New topics")
if st.button("Check the last 7 days"):
    since = datetime.now(timezone.utc) - timedelta(days=7)
    for a in alerts.scan(repo.questions_since(since, RouteReason.NEW_TOPIC)):
        repo.save_alert(a)
open_alerts = repo.open_alerts()
if not open_alerts:
    st.caption("No open alerts.")
for a in open_alerts:
    with st.container(border=True):
        st.markdown(f"**{a.count} new-topic questions about “{a.topic}”** since {a.raised_at:%d %b}")
        for qid in a.example_ids:
            q = repo.get_question(qid)
            if q:
                st.caption("· " + q.text)
        if st.button("Done", key=f"al-{a.id}"):
            repo.set_alert_status(a.id, "handled")
            st.rerun()
