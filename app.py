"""Entry point for the AI Interviewer Streamlit application.

This module configures the Streamlit page and routes the user to either the
start screen or the interview workflow based on the current session state.
"""

import streamlit as st

from src.interview import init_state
from src.ui import render_interview_screen, render_start_screen


st.set_page_config(page_title="AI Interviewer", page_icon="🎯")
st.title("🎯 AI Interviewer")

# Initialize all expected session-state keys once per app session.
init_state()

# Render the correct screen for the current phase of the interview flow.
if st.session_state.phase == "start":
    render_start_screen()
else:
    render_interview_screen()
