"""Standalone prompt-comparison script for summary evaluation.

This script is not required to run the main app. It exists as an experiment to
compare summary-prompt variants using an LLM-as-a-judge workflow.
"""

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()
MODEL = "gpt-4o-mini"

# Fixed candidate profile used to compare different summary-prompt variants.
CANDIDATE = {
    "name": "Alex",
    "communication_score": 72,
    "technical_score": 88,
    "problem_solving_score": 80,
    "behavioral_score": 55,
    "overall_score": 74,
    "detailed_eval": """
Q1 [Behavioral] - Conflict with a teammate: Alex said they avoid conflict and let things resolve themselves.
Score: 50% - No concrete story, no resolution described.

Q2 [Behavioral] - Project you are proud of: Mentioned building a REST API but gave very little detail.
Score: 60% - Some content but lacked depth.

Q3 [Behavioral] - Receiving critical feedback: Was slightly defensive about a past code review.
Score: 55% - Missed the growth angle.

Q4 [Behavioral] - Prioritization under pressure: Said they make a to-do list and focus on urgent tasks.
Score: 58% - Generic, no real example.

Q5 [Technical] - Stack vs queue: Gave a textbook-perfect explanation with real use cases.
Score: 95% - Excellent.

Q6 [Technical] - SQL query optimization: Walked through indexing, EXPLAIN, and the N+1 problem clearly.
Score: 91% - Thorough and technically strong.

Q7 [Technical] - Authentication vs authorization: Precise definitions with a real project example.
Score: 92% - Expert-level answer.
""",
}

# Candidate summary-prompt variants being compared.
PROMPTS = {
    "A_zero_shot": """You are an interview evaluator. Write a summary report for {name} based on the evaluation below.
Include strengths, areas for improvement, and an overall summary.

Communication: {communication_score}%  Technical: {technical_score}%
Problem Solving: {problem_solving_score}%  Behavioral: {behavioral_score}%
Overall: {overall_score}%

{detailed_eval}""",
    "B_few_shot": """You are given a detailed interview evaluation. Write a SHORT, natural summary for the candidate.
Keep Strengths, Areas for Improvement, and Summary under 150 words total.

Rules:
- Do NOT reference question numbers like Q1, Q2, etc.
- Write naturally as if you are a human interviewer giving verbal feedback
- Use EXACTLY the scores provided below

--- EXAMPLES ---
BAD (do not write like this):
"In Q1 the candidate scored 50%. In Q5 they scored 95%. They have strengths in Q5, Q6, Q7."
Why bad: references question numbers, no human voice, reads like a data dump.

GOOD (write like this):
"Alex demonstrated exceptional technical depth -- their answers on low-level concepts
were precise and grounded in real experience. The main gap is on the behavioral side,
where answers tended to be vague and lacked concrete stories."
Why good: natural voice, describes the person, identifies patterns.
--- END EXAMPLES ---

## Interview Evaluation Report for {name}
Communication: {communication_score}%  Technical: {technical_score}%
Problem Solving: {problem_solving_score}%  Behavioral: {behavioral_score}%
Overall: {overall_score}%

**Strengths:**
**Areas for Improvement:**
**Summary:**

{detailed_eval}""",
    "C_chain_of_thought": """You are an expert interview evaluator. Before writing the summary, reason through these steps:

Step 1 - What are the 2-3 clearest STRENGTHS based on patterns across all answers?
Step 2 - What are the 2-3 most important AREAS FOR IMPROVEMENT, based on patterns?
Step 3 - How would you describe this candidate AS A PERSON in 2 sentences?

Then write the final report. Do NOT mention question numbers (Q1, Q2, etc.).

## Interview Evaluation Report for {name}
Communication: {communication_score}%  Technical: {technical_score}%
Problem Solving: {problem_solving_score}%  Behavioral: {behavioral_score}%
Overall: {overall_score}%

**Strengths:**
**Areas for Improvement:**
**Summary:**

{detailed_eval}""",
}

# Judge prompt that scores each generated summary on four qualitative dimensions.
JUDGE_PROMPT = """You are evaluating an AI-generated interview summary. Score it on 4 dimensions (1-5 each).

Candidate scores: Communication {communication_score}%, Technical {technical_score}%,
Problem Solving {problem_solving_score}%, Behavioral {behavioral_score}%, Overall {overall_score}%

A good summary should:
- Highlight Alex's strong technical skills as a standout quality
- Note that behavioral answers lacked specific stories
- Write naturally without referencing Q1/Q2/etc.

Summary to evaluate:
{response}

Scoring rubric:
- Coherence (1-5): Is it well structured and logical?
- Relevance (1-5): Does it cover the candidate's actual strengths/gaps specifically?
- Fluency  (1-5): Does it sound natural and human? (penalize Q1/Q2 references heavily)
- Consistency (1-5): Do the tone and advice match the scores?

Respond in EXACTLY this format:
Coherence: <score> | <reason>
Relevance: <score> | <reason>
Fluency: <score> | <reason>
Consistency: <score> | <reason>"""


def get_summary(prompt_template):
    """Generate a candidate-facing summary for one prompt variant."""
    prompt = prompt_template.format(**CANDIDATE)
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
    )
    return response.choices[0].message.content


def judge(response):
    """Ask the judge model to evaluate a generated summary."""
    prompt = JUDGE_PROMPT.format(**CANDIDATE, response=response)
    result = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return result.choices[0].message.content


def parse_scores(judge_output):
    """Extract numeric judge scores from the plain-text rubric output."""
    scores = {}
    for dimension in ["Coherence", "Relevance", "Fluency", "Consistency"]:
        for line in judge_output.splitlines():
            if line.strip().startswith(f"{dimension}:"):
                try:
                    score = int(line.split(":")[1].split("|")[0].strip()[0])
                    scores[dimension] = score
                except (ValueError, IndexError):
                    scores[dimension] = 0
    scores["Overall"] = round(sum(scores.values()) / 4, 2)
    return scores


print("Running LLM-as-Judge comparison on SUMMARY_PROMPT...\n")

all_results = {}

for variant_name, prompt_template in PROMPTS.items():
    print(f"  Testing {variant_name}...")
    response = get_summary(prompt_template)
    judgment = judge(response)
    scores = parse_scores(judgment)
    all_results[variant_name] = {
        "response": response,
        "judgment": judgment,
        "scores": scores,
    }

print("\n" + "=" * 60)
print("RESULTS")
print("=" * 60)

header = (
    f"{'Variant':<25} {'Coherence':>10} {'Relevance':>10} "
    f"{'Fluency':>10} {'Consistency':>12} {'Overall':>8}"
)
print(header)
print("-" * 80)

for variant, data in all_results.items():
    scores = data["scores"]
    print(
        f"{variant:<25} {scores.get('Coherence', 0):>10} "
        f"{scores.get('Relevance', 0):>10} {scores.get('Fluency', 0):>10} "
        f"{scores.get('Consistency', 0):>12} {scores.get('Overall', 0):>8}"
    )

best_variant = max(all_results, key=lambda item: all_results[item]["scores"]["Overall"])
print(f"\nBest variant: {best_variant} ({all_results[best_variant]['scores']['Overall']}/5)")

print("\n" + "=" * 60)
print("JUDGE REASONING PER VARIANT")
print("=" * 60)

for variant, data in all_results.items():
    print(f"\n-- {variant} --")
    print(data["judgment"])
