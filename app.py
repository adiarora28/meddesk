"""MedDesk home page: choose a role and sign in."""

import streamlit as st

from meddesk import ui

st.set_page_config(page_title="MedDesk", page_icon="💊", layout="wide")

st.title("MedDesk")
st.caption("Routine medicine questions answered straight away; everything else goes to the pharmacist.")

role = st.session_state.get("role")
if role:
    who = st.session_state.get("name", "")
    st.success(f"Signed in as {who} ({'nurse or doctor' if role == 'nurse' else 'pharmacist'}).")
    if role == "nurse":
        st.page_link("pages/1_Ask.py", label="Ask a question", icon="❓")
    else:
        st.page_link("pages/2_Queue.py", label="Open the review queue", icon="📥")
        st.page_link("pages/3_Insights.py", label="Alerts and cut-off", icon="📈")
    if st.button("Sign out"):
        st.session_state.clear()
        st.rerun()
    st.stop()

nurse, pharmacist = st.tabs(["Nurse or doctor", "Pharmacist"])

with nurse:
    with st.form("nurse"):
        name = st.text_input("Your name")
        ward = st.text_input("Ward")
        if st.form_submit_button("Continue"):
            if not name.strip():
                st.error("Please enter your name.")
            else:
                st.session_state.update(role="nurse", name=name.strip(), ward=ward.strip())
                st.rerun()

with pharmacist:
    with st.form("pharmacist"):
        name = st.text_input("Your name", value="Claire")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            if password != ui.settings().pharmacist_password:
                st.error("Wrong password.")
            else:
                st.session_state.update(role="pharmacist", name=name.strip() or "Pharmacist")
                st.rerun()
