import os
import shutil
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

_BUNDLED_DATA_DIR = BASE_DIR / "data"
if os.getenv("VERCEL"):
    DATA_DIR = Path("/tmp/eduguide_data")
    if not DATA_DIR.exists() and _BUNDLED_DATA_DIR.exists():
        shutil.copytree(_BUNDLED_DATA_DIR, DATA_DIR, dirs_exist_ok=True)
else:
    DATA_DIR = _BUNDLED_DATA_DIR

UPLOAD_DIR = DATA_DIR / "uploads"
AVATAR_DIR = DATA_DIR / "avatars"
VECTOR_DIR = DATA_DIR / "vectorstore"
SAMPLE_DIR = DATA_DIR / "sample_docs"

for _d in (DATA_DIR, UPLOAD_DIR, AVATAR_DIR, VECTOR_DIR, SAMPLE_DIR):
    _d.mkdir(parents=True, exist_ok=True)


class Settings:
    APP_NAME: str = "EduGuide AI"
    APP_VERSION: str = "1.0.0"

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{(DATA_DIR / 'eduguide.db').as_posix()}"
    )
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", "eduguide-ai-local-dev-secret-key-2026-please-rotate"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10080")
    )

    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "").strip()
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

    RAG_CHUNK_SIZE: int = int(os.getenv("RAG_CHUNK_SIZE", "750"))
    RAG_CHUNK_OVERLAP: int = int(os.getenv("RAG_CHUNK_OVERLAP", "140"))
    RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", "5"))
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "25"))

    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if o.strip()
    ]


settings = Settings()
