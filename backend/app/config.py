from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    ollama_host: str = "http://localhost:11434"
    ollama_llm_model: str = "llama3.1:8b"
    ollama_embed_model: str = "nomic-embed-text"

    database_url: str = "sqlite:///./data/app.db"
    vector_store_dir: str = "./data/vector_store"

    supported_roles: str = "ai_ml,data_science"

    @property
    def roles(self) -> list[str]:
        return [r.strip() for r in self.supported_roles.split(",") if r.strip()]


ROLE_LABELS = {
    "ai_ml": "AI/ML Engineer",
    "data_science": "Data Scientist / Applied ML Engineer",
}

settings = Settings()
