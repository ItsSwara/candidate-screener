from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import ROLE_LABELS, settings
from app.database import get_db
from app.models import InterviewSession
from app.schemas import ResumeUploadOut, RoleInfo
from app.services.resume_parser import extract_text_from_pdf_bytes, parse_resume

router = APIRouter(prefix="/api", tags=["resume"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@router.get("/roles", response_model=list[RoleInfo])
def list_roles():
    return [RoleInfo(key=k, label=ROLE_LABELS.get(k, k)) for k in settings.roles]


@router.post("/resume/upload", response_model=ResumeUploadOut)
async def upload_resume(
    role: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if role not in settings.roles:
        raise HTTPException(status_code=400, detail=f"Unsupported role '{role}'")

    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="File too large (max 5MB)")

    filename = file.filename or "resume"
    if filename.lower().endswith(".pdf"):
        text = extract_text_from_pdf_bytes(data)
    else:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Unsupported file type; upload PDF or plain text")

    text = text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Could not extract any text from the resume")

    extracted = parse_resume(text)

    session = InterviewSession(
        role=role,
        resume_filename=filename,
        resume_text=text,
        extracted_skills=extracted["skills"],
        extracted_technologies=extracted["technologies"],
        extracted_domains=extracted["domains"],
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return ResumeUploadOut(
        session_id=session.id,
        role=session.role,
        extracted_skills=session.extracted_skills,
        extracted_technologies=session.extracted_technologies,
        extracted_domains=session.extracted_domains,
    )
