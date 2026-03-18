"""Streamlit UI components for the AI Interviewer app.

This module renders the start screen, interview chat, progress indicators,
role-analysis panel, final evaluation, and reset controls.
"""

import streamlit as st

from src.ai import (
    calculate_scores,
    generate_detailed_eval,
    generate_score_json,
    generate_summary,
    get_ai_response,
)
from src.interview import (
    ANSWER_MAX_LENGTH,
    build_transcript,
    is_hidden,
    reset_interview,
    start_interview,
    validate_inputs,
)


def display_progress():
    """Render interview progress based on the current question count."""
    count = st.session_state.question_count
    progress = min(count / 7, 1.0)
    st.progress(progress, text=f"Question {count} of 7")


def display_chat_history():
    """Render the visible conversation history in chat-message containers."""
    for message in st.session_state.messages:
        if not is_hidden(message):
            with st.chat_message(message["role"]):
                st.markdown(message["content"])


def display_job_analysis():
    """Show the structured role analysis extracted from the job description."""
    analysis = st.session_state.job_analysis
    if not analysis:
        return

    with st.expander("📋 Role Analysis", expanded=False):
        col1, col2 = st.columns(2)

        with col1:
            st.markdown(f"**Position:** {analysis.get('role_title', '—')}")
            st.markdown(f"**Seniority:** {analysis.get('seniority_level', '—')}")
            st.markdown(f"**Industry:** {analysis.get('industry', '—')}")

        with col2:
            skills = analysis.get("key_technical_skills", [])
            areas = analysis.get("focus_areas", [])
            st.markdown(f"**Key Skills:** {', '.join(skills) if skills else '—'}")
            st.markdown(f"**Focus Areas:** {', '.join(areas) if areas else '—'}")


def handle_user_input():
    """Read the candidate answer, request the next AI turn, and advance the flow."""
    user_input = st.chat_input("Type your answer here...")

    if not user_input:
        return

    if len(user_input.strip()) > ANSWER_MAX_LENGTH:
        st.warning(
            f"⚠️ Answer is too long. Please keep it under {ANSWER_MAX_LENGTH} characters."
        )
        return

    st.session_state.answer_count += 1
    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            ai_message = get_ai_response(st.session_state.messages)
        st.markdown(ai_message)

    st.session_state.messages.append({"role": "assistant", "content": ai_message})

    if any(f"Question {number}/7:" in ai_message for number in range(1, 8)):
        st.session_state.question_count += 1

    interview_done = "[INTERVIEW COMPLETE]" in ai_message

    # Safety fallback in case the model does not terminate the interview correctly.
    if not interview_done and st.session_state.answer_count >= 13:
        st.warning(
            "⚠️ The interview has gone on longer than expected. "
            "Ending now and generating your evaluation."
        )
        interview_done = True

    if interview_done:
        st.session_state.phase = "evaluating"

    st.rerun()


def render_start_screen():
    """Render the initial form where the candidate starts a new interview."""
    st.subheader("Welcome! Let's prepare for your interview.")

    name = st.text_input(
        label="Your name:",
        placeholder="e.g. John Malkovich",
    )

    job_description = st.text_area(
        label="Paste the job description here:",
        placeholder=(
            "e.g. We are looking for a Software Engineer with 3+ years of "
            "experience in Python..."
        ),
        height=200,
    )

    st.caption(
        "💡 Tip: Include the role title, required skills, and key responsibilities. "
        "The more detail you provide, the more tailored your interview will be."
    )

    st.info(
        "ℹ️ The interview consists of 7 questions "
        "(4 behavioral and 3 technical) tailored to the job description you provide. "
        'You can skip a question by typing "skip".'
    )

    if st.button("🚀 Start Interview"):
        is_valid, error_message = validate_inputs(name, job_description)
        if not is_valid:
            st.warning(error_message)
        else:
            start_interview(name, job_description)
            st.rerun()


def render_interview_screen():
    """Render the active interview, evaluation state, and completed state."""
    display_job_analysis()

    if st.session_state.phase == "interview":
        display_progress()

    if st.session_state.phase == "evaluating":
        display_chat_history()
        name = st.session_state.candidate_name
        transcript = build_transcript()

        with st.spinner("Scoring the interview..."):
            score_data = generate_score_json(transcript)

        scores = calculate_scores(score_data)
        st.session_state.scores = scores

        detailed_eval = generate_detailed_eval(name, scores, transcript)
        st.session_state.detailed_eval = detailed_eval

        summary = generate_summary(name, detailed_eval, scores)
        st.session_state.messages.append({"role": "assistant", "content": summary})
        st.session_state.phase = "completed"
        st.rerun()

    display_chat_history()

    if st.session_state.phase == "interview":
        handle_user_input()

    if st.session_state.phase == "completed":
        st.success(f"🎉 Interview complete, {st.session_state.candidate_name}!")

        if not st.session_state.show_detailed:
            st.caption(
                "The detailed breakdown shows a per-question analysis with ideal "
                "answers, what was missing, and how each score was calculated."
            )
            if st.button("🔍 Show Detailed Question Breakdown"):
                st.session_state.show_detailed = True
                st.rerun()
        else:
            st.markdown("---")
            st.markdown(st.session_state.detailed_eval)
            if st.button("🔼 Hide Detailed Breakdown"):
                st.session_state.show_detailed = False
                st.rerun()

        if st.button("🔄 Start New Interview"):
            reset_interview()
            st.rerun()
