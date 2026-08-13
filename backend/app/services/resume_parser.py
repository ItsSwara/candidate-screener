import io

from pypdf import PdfReader

from app.services.llm import generate_json

EXTRACTION_SYSTEM = (
    "You are a precise resume analyzer. You extract structured facts from resumes "
    "and return ONLY valid JSON, with no commentary and no markdown fences."
)

EXTRACTION_PROMPT_TEMPLATE = """Read the resume text below and extract structured information.

Return a JSON object with exactly these keys:
- "skills": list of specific technical skills (e.g. "REST API design", "gradient boosting")
- "technologies": list of concrete tools/languages/frameworks (e.g. "Python", "PyTorch", "PostgreSQL")
- "domains": list of domain/industry exposure areas (e.g. "computer vision", "fintech", "NLP"). Empty list if none evident.
- "experience_level": one of "junior", "mid", "senior" based on years of experience and role seniority described.
- "summary": one or two sentence summary of the candidate's background.

Resume text:
---
{resume_text}
---

Return only the JSON object.
"""


def extract_text_from_pdf_bytes(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def parse_resume(text: str) -> dict:
    prompt = EXTRACTION_PROMPT_TEMPLATE.format(resume_text=text[:8000])
    result = generate_json(prompt, system=EXTRACTION_SYSTEM)

    return {
        "skills": [str(s) for s in result.get("skills", [])][:20],
        "technologies": [str(s) for s in result.get("technologies", [])][:20],
        "domains": [str(s) for s in result.get("domains", [])][:10],
        "experience_level": result.get("experience_level", "mid"),
        "summary": result.get("summary", ""),
    }
