"""Settings read from environment variables, `.env` or Streamlit secrets.

Streamlit exposes top-level entries of `.streamlit/secrets.toml` as environment
variables, so one settings class covers local runs and deployment (REQ-6.4, REQ-6.5).
"""

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_ignore_empty=True, extra="ignore")

    # Login
    recruiter_username: str = ""
    recruiter_password_hash: SecretStr = SecretStr("")
    session_timeout_minutes: int = Field(30, ge=1)

    # Parsing limits (REQ-2.1)
    max_files: int = Field(100, ge=1)
    max_file_mb: int = Field(5, ge=1)

    # Embedding and matching
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = 384
    chunk_words: int = Field(150, ge=20)
    chunk_overlap_words: int = Field(30, ge=0)
    best_chunks: int = Field(3, ge=1)
    top_n: int = Field(10, ge=5, le=25)

    # Pinecone
    pinecone_api_key: SecretStr = SecretStr("")
    pinecone_index_name: str = "resume-screening"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"
    namespace_retention_days: int = Field(7, ge=1)

    # Groq
    groq_api_key: SecretStr = SecretStr("")
    groq_model: str = "openai/gpt-oss-20b"
    groq_temperature: float = Field(0.1, ge=0, le=0.2)
    llm_resume_word_limit: int = Field(1500, ge=100)

    # Final score weights (REQ-4.7)
    semantic_weight: float = Field(0.4, ge=0)
    llm_weight: float = Field(0.6, ge=0)

    @model_validator(mode="after")
    def _check_combinations(self) -> "Settings":
        if self.semantic_weight + self.llm_weight <= 0:
            raise ValueError("SEMANTIC_WEIGHT and LLM_WEIGHT cannot both be zero")
        if self.chunk_overlap_words >= self.chunk_words:
            raise ValueError("CHUNK_OVERLAP_WORDS must be smaller than CHUNK_WORDS")
        return self

    @property
    def login_configured(self) -> bool:
        return bool(self.recruiter_username and self.recruiter_password_hash.get_secret_value())
