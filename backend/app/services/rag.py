"""Chunking, embedding, and retrieval over role-specific knowledge bases.

Chunking strategy: fixed-size word windows with overlap. This is a deliberate
tradeoff for the assignment's timeframe over semantic/section-aware chunking:
it's cheap, deterministic, and works uniformly across PDFs with very different
internal structure (textbooks, slide-style docs, etc). The overlap (50 words on
a 220-word window) preserves context across chunk boundaries so a concept split
mid-paragraph isn't lost to either chunk alone.
"""

from pathlib import Path

from pypdf import PdfReader

from app.config import BACKEND_DIR, settings
from app.services.llm import embed, embed_batch
from app.services.vector_store import VectorStore

_VECTOR_STORE_ROOT = BACKEND_DIR / settings.vector_store_dir.lstrip("./")
_stores: dict[str, VectorStore] = {}

CHUNK_WORDS = 220
CHUNK_OVERLAP = 50


def _collection(role: str) -> VectorStore:
    if role not in _stores:
        _stores[role] = VectorStore(_VECTOR_STORE_ROOT, f"kb_{role}")
    return _stores[role]


def chunk_text(text: str, chunk_words: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    step = chunk_words - overlap
    for start in range(0, len(words), step):
        chunk = " ".join(words[start : start + chunk_words])
        if chunk.strip():
            chunks.append(chunk)
        if start + chunk_words >= len(words):
            break
    return chunks


def extract_pdf_text(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def ingest_role(role: str, kb_dir: Path, batch_size: int = 32) -> int:
    """Ingest all PDFs under kb_dir into the role's Chroma collection. Returns chunk count."""
    collection = _collection(role)
    existing = collection.count()
    if existing > 0:
        print(f"[{role}] collection already has {existing} chunks, skipping (delete data/chroma to re-ingest)")
        return existing

    total = 0
    for pdf_path in sorted(kb_dir.glob("*.pdf")):
        print(f"[{role}] extracting {pdf_path.name}")
        text = extract_pdf_text(pdf_path)
        chunks = chunk_text(text)
        print(f"[{role}] {pdf_path.name}: {len(chunks)} chunks")

        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            embeddings = embed_batch(batch)
            ids = [f"{pdf_path.stem}-{i + j}" for j in range(len(batch))]
            metadatas = [{"source": pdf_path.name, "chunk_index": i + j} for j in range(len(batch))]
            collection.add(ids=ids, embeddings=embeddings, documents=batch, metadatas=metadatas)
            total += len(batch)
            print(f"[{role}] {pdf_path.name}: embedded {total} chunks so far")

    return total


def retrieve(role: str, query: str, top_k: int = 5) -> list[dict]:
    collection = _collection(role)
    if collection.count() == 0:
        return []
    query_embedding = embed(query)
    return collection.query(query_embedding, n_results=top_k)
