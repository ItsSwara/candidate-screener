from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import ROLE_LABELS
from app.database import get_db
from app.models import InterviewQuestion, InterviewSession
from app.schemas import (
    AnswerSubmitOut,
    AnswerSubmitRequest,
    QuestionOut,
    StartInterviewRequest,
    SummaryOut,
    SummaryQA,
)
from app.services.interview import (
    TOTAL_QUESTIONS,
    generate_feedback,
    generate_overall_insight,
    generate_question,
    pick_topics,
)

router = APIRouter(prefix="/api/interview", tags=["interview"])


def _get_session(db: Session, session_id: str) -> InterviewSession:
    session = db.get(InterviewSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


def _create_next_question(db: Session, session: InterviewSession) -> InterviewQuestion:
    topics = pick_topics(
        session.extracted_skills, session.extracted_technologies, session.extracted_domains,
        ROLE_LABELS.get(session.role, session.role),
    )
    order_index = len(session.questions)
    topic = topics[order_index]

    previous_questions = [q.question_text for q in session.questions]
    candidate_context = ", ".join((session.extracted_skills + session.extracted_technologies)[:8])

    question_text, hits = generate_question(
        role=session.role,
        resume_summary=session.resume_text[:500],
        candidate_context=candidate_context,
        topic=topic,
        previous_questions=previous_questions,
    )

    question = InterviewQuestion(
        session_id=session.id,
        order_index=order_index,
        topic=topic,
        question_text=question_text,
        retrieved_context=hits,
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


def _to_question_out(q: InterviewQuestion) -> QuestionOut:
    return QuestionOut(
        question_id=q.id,
        order_index=q.order_index,
        topic=q.topic,
        question_text=q.question_text,
        is_last=q.order_index == TOTAL_QUESTIONS - 1,
    )


@router.post("/start", response_model=QuestionOut)
def start_interview(payload: StartInterviewRequest, db: Session = Depends(get_db)):
    session = _get_session(db, payload.session_id)
    if session.questions:
        raise HTTPException(status_code=400, detail="Interview already started for this session")
    question = _create_next_question(db, session)
    return _to_question_out(question)


@router.post("/answer", response_model=AnswerSubmitOut)
def submit_answer(payload: AnswerSubmitRequest, db: Session = Depends(get_db)):
    session = _get_session(db, payload.session_id)
    question = db.get(InterviewQuestion, payload.question_id)
    if not question or question.session_id != session.id:
        raise HTTPException(status_code=404, detail="Question not found for this session")
    if question.answer_text is not None:
        raise HTTPException(status_code=400, detail="Question already answered")

    feedback = generate_feedback(question.question_text, question.retrieved_context, payload.answer_text)
    question.answer_text = payload.answer_text
    question.answer_feedback = feedback
    db.commit()

    next_question_out = None
    if len(session.questions) < TOTAL_QUESTIONS:
        db.refresh(session)
        next_q = _create_next_question(db, session)
        next_question_out = _to_question_out(next_q)
    else:
        session.status = "completed"
        db.commit()

    return AnswerSubmitOut(feedback=feedback, next_question=next_question_out)


@router.get("/{session_id}/summary", response_model=SummaryOut)
def get_summary(session_id: str, db: Session = Depends(get_db)):
    session = _get_session(db, session_id)
    if not session.questions or session.questions[-1].answer_text is None:
        raise HTTPException(status_code=400, detail="Interview not yet completed")

    transcript = "\n\n".join(
        f"Q{q.order_index + 1} ({q.topic}): {q.question_text}\nA: {q.answer_text}" for q in session.questions
    )
    insight = generate_overall_insight(session.role, session.resume_text[:500], transcript)

    return SummaryOut(
        session_id=session.id,
        role=session.role,
        resume_filename=session.resume_filename,
        extracted_skills=session.extracted_skills,
        extracted_technologies=session.extracted_technologies,
        extracted_domains=session.extracted_domains,
        qa=[
            SummaryQA(
                order_index=q.order_index,
                topic=q.topic,
                question_text=q.question_text,
                answer_text=q.answer_text,
                answer_feedback=q.answer_feedback,
            )
            for q in session.questions
        ],
        overall_insight=insight,
    )
