from pydantic import BaseModel


class RoleInfo(BaseModel):
    key: str
    label: str


class StartInterviewRequest(BaseModel):
    session_id: str


class QuestionOut(BaseModel):
    question_id: str
    order_index: int
    topic: str
    question_text: str
    is_last: bool


class ResumeUploadOut(BaseModel):
    session_id: str
    role: str
    extracted_skills: list[str]
    extracted_technologies: list[str]
    extracted_domains: list[str]


class AnswerSubmitRequest(BaseModel):
    session_id: str
    question_id: str
    answer_text: str


class AnswerSubmitOut(BaseModel):
    feedback: str
    next_question: QuestionOut | None


class SummaryQA(BaseModel):
    order_index: int
    topic: str
    question_text: str
    answer_text: str | None
    answer_feedback: str | None


class SummaryOut(BaseModel):
    session_id: str
    role: str
    resume_filename: str
    extracted_skills: list[str]
    extracted_technologies: list[str]
    extracted_domains: list[str]
    qa: list[SummaryQA]
    overall_insight: str
