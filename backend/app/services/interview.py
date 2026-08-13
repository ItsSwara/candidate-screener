"""Context construction, question generation, and answer evaluation.

Pipeline per question: Resume + Role -> topic selection -> RAG retrieval -> LLM
question generation, grounded in retrieved chunks so questions aren't generic
template output. Each question's retrieved context is stored on the row for
traceability (Context -> Question -> Answer -> Storage).
"""

from app.config import ROLE_LABELS
from app.services.llm import generate, generate_json
from app.services.rag import retrieve

TOTAL_QUESTIONS = 5

QUESTION_SYSTEM = (
    "You are a rigorous but fair technical interviewer. You write a single "
    "interview question at a time, grounded strictly in the provided reference "
    "material. You return ONLY valid JSON, no commentary, no markdown fences."
)

QUESTION_PROMPT_TEMPLATE = """Role being interviewed for: {role_label}

Candidate background summary: {resume_summary}
Candidate's relevant skills/technologies for this topic: {candidate_context}

Topic to probe: {topic}

Reference material retrieved from the role's knowledge base (use this to ground
the question - do not invent facts outside of it, but you may phrase the
question to test whether the candidate understands or can apply these ideas):
---
{retrieved_context}
---

Previously asked questions in this session (do not repeat these or their exact angle):
{previous_questions}

Write ONE interview question that:
- Is specific to "{topic}" and grounded in the reference material above
- Is calibrated to the candidate's apparent background (not generic/template)
- Tests conceptual understanding and/or applied reasoning, not just recall
- Is a single, clear, self-contained question (1-3 sentences)

Return a JSON object: {{"question": "..."}}
"""

FEEDBACK_SYSTEM = (
    "You are a technical interviewer giving brief, constructive feedback on one "
    "answer. Return ONLY valid JSON, no commentary, no markdown fences."
)

FEEDBACK_PROMPT_TEMPLATE = """Question asked: {question}

Reference material the question was grounded in:
---
{retrieved_context}
---

Candidate's answer: {answer}

Give brief (2-3 sentence) constructive feedback on this answer: note what was
correct, what was missing or incorrect, and one concrete way to improve it.
Be specific, not generic. Base correctness on the reference material where relevant.

Return a JSON object: {{"feedback": "..."}}
"""

INSIGHT_SYSTEM = (
    "You are a technical interviewer writing a brief final assessment. Return "
    "ONLY valid JSON, no commentary, no markdown fences."
)

INSIGHT_PROMPT_TEMPLATE = """Role: {role_label}
Candidate summary: {resume_summary}

Full interview transcript:
{transcript}

Write a brief (3-5 sentence) overall assessment of the candidate's performance:
strengths shown, gaps observed, and a general recommendation (not a hire/no-hire
decision, just a candid technical read on their demonstrated understanding).

Return a JSON object: {{"insight": "..."}}
"""


def pick_topics(skills: list[str], technologies: list[str], domains: list[str], role_label: str) -> list[str]:
    pool = [t for t in (skills + technologies + domains) if t]
    if not pool:
        pool = [role_label]
    topics = []
    i = 0
    while len(topics) < TOTAL_QUESTIONS:
        topics.append(pool[i % len(pool)])
        i += 1
    return topics[:TOTAL_QUESTIONS]


def build_query(topic: str, role_label: str) -> str:
    return f"{topic} in the context of {role_label}"


def generate_question(
    role: str,
    resume_summary: str,
    candidate_context: str,
    topic: str,
    previous_questions: list[str],
) -> tuple[str, list[dict]]:
    role_label = ROLE_LABELS.get(role, role)
    hits = retrieve(role, build_query(topic, role_label), top_k=4)
    context_text = "\n\n".join(h["text"] for h in hits) if hits else "(no specific reference retrieved)"

    prompt = QUESTION_PROMPT_TEMPLATE.format(
        role_label=role_label,
        resume_summary=resume_summary or "not provided",
        candidate_context=candidate_context or topic,
        topic=topic,
        retrieved_context=context_text[:4000],
        previous_questions="\n".join(f"- {q}" for q in previous_questions) or "(none yet)",
    )
    result = generate_json(prompt, system=QUESTION_SYSTEM)
    question_text = result.get("question", "").strip()
    if not question_text:
        question_text = f"Can you explain your understanding of {topic} and how you've applied it?"
    return question_text, hits


def generate_feedback(question: str, retrieved_context: list[dict], answer: str) -> str:
    context_text = "\n\n".join(h["text"] for h in retrieved_context) if retrieved_context else "(none)"
    prompt = FEEDBACK_PROMPT_TEMPLATE.format(
        question=question, retrieved_context=context_text[:3000], answer=answer
    )
    try:
        result = generate_json(prompt, system=FEEDBACK_SYSTEM)
        return result.get("feedback", "").strip() or "Answer recorded."
    except ValueError:
        return generate(f"Briefly critique this interview answer in 2-3 sentences:\nQ: {question}\nA: {answer}")


def generate_overall_insight(role: str, resume_summary: str, transcript: str) -> str:
    role_label = ROLE_LABELS.get(role, role)
    prompt = INSIGHT_PROMPT_TEMPLATE.format(
        role_label=role_label, resume_summary=resume_summary or "not provided", transcript=transcript[:6000]
    )
    try:
        result = generate_json(prompt, system=INSIGHT_SYSTEM)
        return result.get("insight", "").strip() or "Session completed."
    except ValueError:
        return generate(f"Write a brief overall technical assessment based on this transcript:\n{transcript[:4000]}")
