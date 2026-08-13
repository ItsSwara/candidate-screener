# Candidate Screener — AI-Powered Role-Based Interview System

An end-to-end system that takes a candidate's resume and a target role, and runs a
structured technical interview where each question is generated on the fly —
grounded in a role-specific knowledge base via Retrieval-Augmented Generation (RAG),
not pulled from a static question bank.

Built for the PGAGI AI/ML & Backend Engineering Intern assignment.

## Stack

| Layer        | Choice                                                        |
|--------------|-----------------------------------------------------------------|
| Frontend     | React + Vite                                                   |
| Backend      | FastAPI (Python)                                                |
| LLM          | Ollama, running `llama3.1:8b` locally                           |
| Embeddings   | Ollama, running `nomic-embed-text` locally                      |
| Vector store | Custom numpy-based cosine-similarity store (see below)          |
| Relational DB| SQLite via SQLAlchemy                                           |

**Why Ollama instead of a hosted API (OpenAI/Anthropic):** free, runs entirely
locally, no API keys or billing to set up for grading. The tradeoff is inference
speed — an 8B model on CPU takes 10–70s per call depending on prompt size. The UI
surfaces loading states for this explicitly rather than hiding it.

**Why a custom vector store instead of Chroma/FAISS/Pinecone:** the corpus here is
a handful of textbooks (a few thousand chunks per role), and the dev machine lacked
a C++ toolchain to build native vector-index wheels. Brute-force cosine similarity
over a few thousand 768-dim vectors in numpy is sub-100ms — no retrieval-quality or
latency cost at this scale, just less infrastructure. See
[`backend/app/services/vector_store.py`](backend/app/services/vector_store.py) for
the swap point if the corpus grows.

## Architecture

```
Resume (PDF/txt)
      │
      ▼
[Resume Parser] ── LLM (Ollama) extracts skills / technologies / domains as JSON
      │
      ▼
[Topic Selection] ── round-robins over extracted skills/tech/domains, one per question
      │
      ▼
[RAG Retrieval] ── embed(topic + role) → cosine search over role's knowledge-base
      │             chunks (embedded once at ingest time)
      ▼
[Question Generation] ── LLM writes one question, grounded in retrieved chunks,
      │                   aware of resume context and prior questions (no repeats)
      ▼
[Interactive Interview] ── candidate answers in the UI, session held server-side
      │
      ▼
[Feedback + Storage] ── LLM critiques the answer against the same retrieved context;
      │                  question + retrieved context + answer + feedback all stored
      ▼
[Summary] ── LLM writes an overall assessment from the full transcript
```

Every question row stores the exact chunks it was grounded in
(`InterviewQuestion.retrieved_context`), so the Context → Question → Answer →
Storage pipeline is fully traceable — you can always see *why* a given question
was asked.

### Backend layout

```
backend/
  app/
    main.py                 FastAPI app, CORS, router registration
    config.py                Settings (env-driven), role labels
    database.py               SQLite/SQLAlchemy session setup
    models.py                 InterviewSession, InterviewQuestion ORM models
    schemas.py                 Pydantic request/response models
    routers/
      resume.py                POST /api/resume/upload, GET /api/roles
      interview.py              POST /api/interview/start, /answer, GET /summary
    services/
      llm.py                    Thin Ollama client (generate, embed, generate_json)
      resume_parser.py           PDF text extraction + LLM-based structured extraction
      rag.py                     Chunking, ingestion, retrieval
      vector_store.py             Numpy-backed persistent cosine-similarity store
      interview.py                Topic selection, question/feedback/insight prompts
  kb/<role>/*.pdf              Role-specific knowledge base source PDFs (gitignored)
  data/                        SQLite DB + persisted vector store (gitignored, regenerated)
  ingest.py                    One-off script: embed all kb/<role>/*.pdf into the vector store
```

### Frontend layout

```
frontend/src/
  App.jsx                     Stage machine: upload -> interview -> summary
  api.js                        fetch wrapper for the backend API
  components/
    UploadScreen.jsx             Role select + resume upload
    InterviewScreen.jsx           One question at a time, answer, feedback, progress dots
    SummaryScreen.jsx              Extracted profile, overall insight, full transcript
```

## Setup

### Prerequisites

- Python 3.11+
- Node 18+
- [Ollama](https://ollama.com) installed and running (`ollama serve`), with:
  ```bash
  ollama pull llama3.1:8b
  ollama pull nomic-embed-text
  ```

### Knowledge base

Place role-specific PDFs under `backend/kb/<role_key>/`. Roles are configured in
`backend/.env` (`SUPPORTED_ROLES`) and labeled in `backend/app/config.py`
(`ROLE_LABELS`). This repo ships pre-ingested embeddings for two roles:

- `ai_ml` — *Pattern Recognition and Machine Learning* (Bishop), *Machine Learning*
  (Tom Mitchell)
- `data_science` — *Master Machine Learning Algorithms* (Brownlee), *Introduction
  to Machine Learning with Python*

To (re)ingest after adding/changing PDFs:

```bash
cd backend
python ingest.py
```

(Skips roles whose vector store already has content — delete
`backend/data/vector_store/<role>/` to force re-ingestion.)

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
cp .env.example .env         # defaults already match a local Ollama install
uvicorn app.main:app --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev                  # http://localhost:5174
```

## Key design decisions

- **Chunking strategy**: fixed-size word windows (220 words, 50-word overlap)
  rather than semantic/section-aware chunking. Deliberate tradeoff for the
  assignment's timeframe — cheap, deterministic, and works uniformly across PDFs
  with wildly different internal structure (textbooks vs. slide-style docs). The
  overlap prevents a concept split mid-paragraph from being lost to either chunk.
- **Resume-driven topic selection**: rather than asking the LLM to pick topics
  freeform (prone to genericness), topics are round-robined directly from the
  candidate's own extracted skills/technologies/domains. This guarantees every
  question is anchored to something the candidate actually claims to know.
- **Traceability over speed**: every question stores its retrieved context
  verbatim, even though this bloats the DB a bit. For an assignment about
  reasoning and design maturity, being able to show *why* a question was asked
  mattered more than storage efficiency.
- **Structured LLM I/O**: all LLM calls request strict JSON (`generate_json` in
  `llm.py`) with a regex fallback to extract the first JSON object/array from the
  raw response, since local models occasionally wrap JSON in markdown fences or
  add stray commentary despite instructions.
- **5 questions per session, hardcoded** (`TOTAL_QUESTIONS` in `services/interview.py`)
  — a fixed-length interview keeps the UI's progress indicator simple and keeps
  demo runs predictable; trivial to make configurable later.

## Known limitations / possible extensions

- Local CPU inference is slow (10–70s per LLM call) — a hosted API would make the
  interaction feel real-time. The UI's loading states are there specifically to
  manage this.
- Answers aren't scored numerically, only critiqued qualitatively — a rubric-based
  score per question would be a natural extension.
- Questions don't currently adapt their *difficulty* based on how well previous
  answers went (only their *topic* varies) — the assignment calls this out as
  optional but valuable.
