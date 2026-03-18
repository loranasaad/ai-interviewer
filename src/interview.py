"""Interview-state management and transcript utilities.

This module owns the interview lifecycle:
- session-state initialization,
- input validation,
- transcript construction,
- interview bootstrapping,
- reset behavior.
"""

import streamlit as st

from src.ai import analyze_job_description, get_ai_response
from src.prompts import INTERVIEWER_SYSTEM_PROMPT, INTERVIEW_STARTER_PROMPT

JOB_DESCRIPTION_MIN_LENGTH = 50
JOB_DESCRIPTION_MAX_LENGTH = 3000
ANSWER_MAX_LENGTH = 2000


def init_state():
    """Initialize all session-state keys used by the app."""
    defaults = {
        "phase": "start",
        "messages": [],
        "candidate_name": "",
        "job_analysis": None,
        "scores": None,
        "detailed_eval": None,
        "summary": None,
        "show_detailed": False,
        "question_count": 0,
        "answer_count": 0,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_interview():
    """Reset the application to its initial pre-interview state."""
    st.session_state.messages = []
    st.session_state.phase = "start"
    st.session_state.candidate_name = ""
    st.session_state.job_analysis = None
    st.session_state.scores = None
    st.session_state.detailed_eval = None
    st.session_state.summary = None
    st.session_state.show_detailed = False
    st.session_state.question_count = 0
    st.session_state.answer_count = 0


def validate_inputs(name, job_description):
    """Validate the candidate name and job description before starting."""
    if not name.strip():
        return False, "Please enter your name."

    allowed = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz -'")
    for char in name:
        if char not in allowed:
            return (
                False,
                "Name can only contain letters, spaces, hyphens, and apostrophes.",
            )

    if not job_description.strip():
        return False, "Please write a job description."

    if len(job_description.strip()) < JOB_DESCRIPTION_MIN_LENGTH:
        return (
            False,
            "Please provide a longer job description "
            f"(at least {JOB_DESCRIPTION_MIN_LENGTH} characters).",
        )

    if len(job_description.strip()) > JOB_DESCRIPTION_MAX_LENGTH:
        return (
            False,
            "Job description is too long. Please keep it under "
            f"{JOB_DESCRIPTION_MAX_LENGTH} characters.",
        )

    return True, ""


def is_hidden(message):
    """Return True for internal setup messages that should not appear in the chat UI."""
    if message["role"] == "system":
        return True
    if message["role"] == "user" and INTERVIEW_STARTER_PROMPT[:20] in message["content"]:
        return True
    return False


def build_transcript():
    """Build a clean transcript string for scoring and written evaluation."""
    transcript = ""
    for message in st.session_state.messages:
        if is_hidden(message):
            continue
        role = (
            "Interviewer"
            if message["role"] == "assistant"
            else st.session_state.candidate_name
        )
        transcript += f"{role}: {message['content']}\n\n"
    return transcript


def start_interview(name, job_description):
    """Analyze the role, seed the prompt context, and ask the first question."""
    with st.spinner("Analyzing the job description..."):
        analysis = analyze_job_description(job_description)
    st.session_state.job_analysis = analysis

    starter_prompt = INTERVIEW_STARTER_PROMPT.format(
        name=name,
        role_title=analysis.get("role_title", "not specified"),
        seniority_level=analysis.get("seniority_level", "not specified"),
        key_skills=", ".join(analysis.get("key_technical_skills", [])),
        focus_areas=", ".join(analysis.get("focus_areas", [])),
        job_description=job_description,
    )

    st.session_state.messages = [
        {"role": "system", "content": INTERVIEWER_SYSTEM_PROMPT},
        {"role": "user", "content": starter_prompt},
    ]

    with st.spinner("Starting the interview..."):
        ai_message = get_ai_response(st.session_state.messages)

    st.session_state.messages.append({"role": "assistant", "content": ai_message})
    st.session_state.phase = "interview"
    st.session_state.candidate_name = name
    st.session_state.question_count += 1
