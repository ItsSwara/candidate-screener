"""Minimal persistent vector store: cosine similarity over numpy arrays.

Chosen over a full vector DB (Chroma/FAISS/Pinecone) because this assignment's
corpus is small (a handful of textbooks, a few thousand chunks per role) and
the target dev machine lacks a C++ toolchain needed to build native vector-index
wheels. Brute-force cosine similarity over a few thousand 768-dim vectors is
sub-100ms, so there's no retrieval-quality or latency cost here - just less
infrastructure. Swap this module for a real vector DB if the corpus grows into
the millions of chunks.
"""

import json
from pathlib import Path

import numpy as np


class VectorStore:
    def __init__(self, root: Path, name: str):
        self.dir = root / name
        self.dir.mkdir(parents=True, exist_ok=True)
        self._embeddings_path = self.dir / "embeddings.npy"
        self._meta_path = self.dir / "meta.json"
        self._load()

    def _load(self):
        if self._embeddings_path.exists() and self._meta_path.exists():
            self._embeddings = np.load(self._embeddings_path)
            meta = json.loads(self._meta_path.read_text(encoding="utf-8"))
            self._ids: list[str] = meta["ids"]
            self._documents: list[str] = meta["documents"]
            self._metadatas: list[dict] = meta["metadatas"]
        else:
            self._embeddings = np.zeros((0, 0), dtype=np.float32)
            self._ids = []
            self._documents = []
            self._metadatas = []

    def _save(self):
        np.save(self._embeddings_path, self._embeddings)
        self._meta_path.write_text(
            json.dumps({"ids": self._ids, "documents": self._documents, "metadatas": self._metadatas}),
            encoding="utf-8",
        )

    def count(self) -> int:
        return len(self._ids)

    def add(self, ids: list[str], embeddings: list[list[float]], documents: list[str], metadatas: list[dict]):
        new_vecs = np.array(embeddings, dtype=np.float32)
        if self._embeddings.size == 0:
            self._embeddings = new_vecs
        else:
            self._embeddings = np.vstack([self._embeddings, new_vecs])
        self._ids.extend(ids)
        self._documents.extend(documents)
        self._metadatas.extend(metadatas)
        self._save()

    def query(self, query_embedding: list[float], n_results: int = 5) -> list[dict]:
        if self.count() == 0:
            return []
        q = np.array(query_embedding, dtype=np.float32)
        norms = np.linalg.norm(self._embeddings, axis=1) * np.linalg.norm(q)
        norms[norms == 0] = 1e-8
        sims = (self._embeddings @ q) / norms
        top_idx = np.argsort(-sims)[: min(n_results, len(sims))]
        return [
            {
                "text": self._documents[i],
                "source": self._metadatas[i].get("source"),
                "score": float(sims[i]),
            }
            for i in top_idx
        ]
