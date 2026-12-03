"""Application settings loaded from environment variables or a local .env file."""

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="CURANEX_", extra="ignore")

    app_name: str = "CuraNex AI"
    environment: str = "development"
    # SQLite for local dev; docker-compose points this at Postgres.
    database_url: str = "sqlite:///./data/curanex.db"
    # Directory for uploaded reports and trained model artifacts (later phases).
    data_dir: str = "./data"
    # Trained model artifacts; each model lives in its own subdirectory.
    models_dir: str = "./models"
    # LLM provider for the RAG assistant: "ollama" (default) or "fake" (tests/offline demo).
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    ollama_embed_model: str = "nomic-embed-text"
    llm_timeout_seconds: float = 120.0
    # Auth. The default secret only works in development; production refuses to start with it.
    jwt_secret: str = "dev-only-insecure-secret-change-me-before-deploying"
    jwt_expire_minutes: int = 60
    # Lets anyone create a clinician account from the sign-in page. Turn off for a public
    # deployment: clinicians can see every patient.
    allow_signup: bool = True
    # "Remember me" sign-ins last this long instead of jwt_expire_minutes.
    jwt_remember_days: int = 7
    # One-time email codes (sign-up verification and password reset).
    email_code_minutes: int = 10
    email_code_max_attempts: int = 5
    email_code_resend_seconds: int = 60
    # Outgoing email. With no SMTP host the code is written to the API log instead, which is
    # fine on your own machine but means nobody else can verify.
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from: str = "CuraNex AI <no-reply@curanex.local>"
    smtp_starttls: bool = True
    # Social sign-in buttons are shown but disabled until these are configured.
    google_client_id: str | None = None
    apple_client_id: str | None = None
    # Optional first-run admin, created on startup if no users exist yet.
    admin_email: str | None = None
    admin_password: str | None = None
    # Retrieval
    rag_chunk_chars: int = 900
    rag_chunk_overlap: int = 150
    rag_top_k: int = 5
    # Cosine cut-off below which chunks are dropped. Model-dependent; tune with app.rag.evaluate.
    rag_min_score: float = 0.0

    @field_validator("jwt_secret", mode="before")
    @classmethod
    def _blank_secret_uses_default(cls, value):
        # A copied .env.example leaves CURANEX_JWT_SECRET= empty; treat that as unset so
        # development still works and production still refuses to start.
        if value is None or (isinstance(value, str) and not value.strip()):
            return cls.model_fields["jwt_secret"].default
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
