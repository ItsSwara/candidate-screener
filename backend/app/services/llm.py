import json
import re

import ollama

from app.config import settings

_client = ollama.Client(host=settings.ollama_host)


def embed(text: str) -> list[float]:
    resp = _client.embeddings(model=settings.ollama_embed_model, prompt=text)
    return resp["embedding"]


def embed_batch(texts: list[str]) -> list[list[float]]:
    return [embed(t) for t in texts]


def generate(prompt: str, system: str | None = None) -> str:
    resp = _client.generate(
        model=settings.ollama_llm_model,
        prompt=prompt,
        system=system,
        stream=False,
    )
    return resp["response"].strip()


def generate_json(prompt: str, system: str | None = None) -> dict:
    """Ask the model for JSON and parse it, tolerating markdown fences / stray text."""
    raw = generate(prompt, system=system)
    match = re.search(r"\{.*\}|\[.*\]", raw, re.DOTALL)
    candidate = match.group(0) if match else raw
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Model did not return valid JSON: {raw[:500]}") from exc
