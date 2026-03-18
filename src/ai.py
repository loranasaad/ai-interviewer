"""OpenAI integration and evaluation helpers for AI Interviewer.

This module centralizes all model calls used by the app:
- free-form chat responses during the interview,
- structured JSON extraction for job analysis and scoring,
- score aggregation,
- detailed evaluation generation,
- final summary generation.
"""

import json

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

from src.prompts import (
    DETAILED_EVAL_PROMPT,
    JOB_ANALYSIS_PROMPT,
    SCORE_JSON_PROMPT,
    SUMMARY_PROMPT,
)

load_dotenv()
client = OpenAI()
DEFAULT_MODEL = "gpt-4o-mini"


def get_ai_response(messages, model=DEFAULT_MODEL, temperature=0.7):
    """Return a text response from the chat model.

    Parameters:
        messages: Chat history in OpenAI chat-completions format.
        model: OpenAI model name.
        temperature: Sampling temperature for response variation.
    """
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
        )
        return response.choices[0].message.content
    except Exception as exc:
        st.error(
            "⚠️ Something went wrong while contacting the AI. "
            f"Please try again. ({type(exc).__name__})"
        )
        st.stop()


def get_json_response(messages, model=DEFAULT_MODEL, temperature=0.3):
    """Return a JSON-decoded response from the chat model."""
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        return json.loads(response.choices[0].message.content)
    except Exception as exc:
        st.error(
            "⚠️ Something went wrong while contacting the AI. "
            f"Please try again. ({type(exc).__name__})"
        )
        st.stop()


def analyze_job_description(job_description):
    """Extract structured role information from a raw job description."""
    prompt = JOB_ANALYSIS_PROMPT.format(job_description=job_description)
    return get_json_response(messages=[{"role": "user", "content": prompt}])


def generate_score_json(transcript):
    """Score the finished interview transcript and return structured results."""
    prompt = SCORE_JSON_PROMPT.format(transcript=transcript)
    return get_json_response(messages=[{"role": "user", "content": prompt}])


def calculate_scores(score_data):
    """Aggregate per-question and category scores into a UI-friendly dict."""
    questions = score_data["questions"]
    behavioral_scores = [q["score"] for q in questions if q["type"] == "behavioral"]
    technical_scores = [q["score"] for q in questions if q["type"] == "technical"]

    behavioral_avg = round(sum(behavioral_scores) / len(behavioral_scores))
    technical_avg = round(sum(technical_scores) / len(technical_scores))
    communication = score_data["communication_score"]
    problem_solving = score_data["problem_solving_score"]
    overall = round(
        (behavioral_avg + technical_avg + communication + problem_solving) / 4
    )

    per_question = {q["number"]: q["score"] for q in questions}

    return {
        "behavioral": behavioral_avg,
        "technical": technical_avg,
        "communication": communication,
        "problem_solving": problem_solving,
        "overall": overall,
        "per_question": per_question,
    }


def format_score_section(scores):
    """Create a markdown section that shows how the final scores were computed."""
    per_question = scores["per_question"]
    behavioral_formula = " + ".join(str(per_question[i]) for i in range(1, 5))
    technical_formula = " + ".join(str(per_question[i]) for i in range(5, 8))

    return f"""
---

## 📊 Score Calculation

**Behavioral Questions (Q1, Q2, Q3, Q4):**  
({behavioral_formula}) / 4 = **{scores['behavioral']}%**

**Technical Questions (Q5, Q6, Q7):**  
({technical_formula}) / 3 = **{scores['technical']}%**

**Communication Skills:** {scores['communication']}%  
*(rated separately based on clarity and professionalism across all 7 answers)*

**Problem Solving:** {scores['problem_solving']}%  
*(rated separately based on structured thinking across all 7 answers)*

**Overall Score:**  
({scores['behavioral']} + {scores['technical']} + {scores['communication']} + {scores['problem_solving']}) / 4 = **{scores['overall']}%**
"""


def generate_detailed_eval(name, scores, transcript):
    """Generate a per-question written evaluation from the transcript."""
    per_question = scores["per_question"]
    eval_message = DETAILED_EVAL_PROMPT.format(
        name=name,
        transcript=transcript,
        q1_score=per_question[1],
        q2_score=per_question[2],
        q3_score=per_question[3],
        q4_score=per_question[4],
        q5_score=per_question[5],
        q6_score=per_question[6],
        q7_score=per_question[7],
    )

    with st.spinner("Writing question-by-question breakdown..."):
        response = get_ai_response(
            messages=[{"role": "user", "content": eval_message}],
            model=DEFAULT_MODEL,
            temperature=0.3,
        )

    return response + format_score_section(scores)


def generate_summary(name, detailed_eval, scores):
    """Generate the short final summary shown to the user after evaluation."""
    summary_message = SUMMARY_PROMPT.format(
        name=name,
        detailed_eval=detailed_eval,
        communication_score=scores["communication"],
        technical_score=scores["technical"],
        problem_solving_score=scores["problem_solving"],
        behavioral_score=scores["behavioral"],
        overall_score=scores["overall"],
    )

    with st.spinner("Generating the evaluation report..."):
        return get_ai_response(
            messages=[{"role": "user", "content": summary_message}],
            model=DEFAULT_MODEL,
            temperature=0.3,
        )
