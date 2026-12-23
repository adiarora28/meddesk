"""Shared Streamlit helpers: one repository, one model client, one topic guard per app."""

from __future__ import annotations

import streamlit as st

from .config import load_settings
from .db import Repository
from .guard import TopicGuard
from .llm import get_client
from .schema import RouteReason, Status

REASON_TEXT = {
    RouteReason.CONFIDENT.value: "Answered automatically: familiar topic, model sure enough",
    RouteReason.REUSED.value: "Answered with the pharmacist's earlier answer to the same question",
    RouteReason.UNSURE.value: "The model was not sure enough",
    RouteReason.NEW_TOPIC.value: "New topic, unlike questions MedDesk was checked on",
    RouteReason.SHADOW_MODE.value: "Learning phase: every question goes to the pharmacist",
    RouteReason.MODEL_ERROR.value: "The model did not respond",
    RouteReason.NURSE_REQUEST.value: "The nurse asked for a check",
}

STATUS_TEXT = {
    Status.NEW.value: "Received",
    Status.ANSWERED_AUTO.value: "Answered by MedDesk (AI)",
    Status.ANSWERED_REUSED.value: "Answered (pharmacist's saved answer)",
    Status.WAITING.value: "Waiting for the pharmacist",
    Status.ANSWERED_VERIFIED.value: "Answered by the pharmacist",
    Status.REJECTED.value: "Please call the pharmacy",
}


@st.cache_resource
def settings():
    return load_settings()


@st.cache_resource
def repo() -> Repository:
    return Repository(settings().database_url)


@st.cache_resource
def client():
    return get_client(settings())


@st.cache_resource(ttl=300)
def topic_guard() -> TopicGuard:
    """Refit every 5 minutes on the questions Claire has verified."""
    return TopicGuard().fit([v["text"] for v in repo().verified_answers()])


def require_role(role: str) -> None:
    """Stop the page unless the visitor signed in with this role on the home page."""
    if st.session_state.get("role") != role:
        st.warning("Please sign in on the home page first.")
        st.page_link("app.py", label="Go to sign-in")
        st.stop()
