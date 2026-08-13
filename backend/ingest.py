"""Run once to embed the knowledge base PDFs into ChromaDB, per role.

Usage: python ingest.py
"""

from app.config import BACKEND_DIR, settings
from app.services.rag import ingest_role


def main():
    for role in settings.roles:
        kb_dir = BACKEND_DIR / "kb" / role
        if not kb_dir.exists():
            print(f"[{role}] no kb directory at {kb_dir}, skipping")
            continue
        count = ingest_role(role, kb_dir)
        print(f"[{role}] done, {count} chunks in collection")


if __name__ == "__main__":
    main()
