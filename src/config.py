from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(path):
        if not Path(path).exists():
            return False
        for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
            if not line or line.strip().startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())
        return True

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
PHASE_A_DIR = ROOT_DIR / "phase-a"
PHASE_B_DIR = ROOT_DIR / "phase-b"
PHASE_C_DIR = ROOT_DIR / "phase-c"
PHASE_D_DIR = ROOT_DIR / "phase-d"
REPORT_DIR = ROOT_DIR / "report"
ENV_PATH = ROOT_DIR / ".env"

load_dotenv(ENV_PATH, override=True)


@dataclass(frozen=True)
class Settings:
    default_model: str
    default_base_url: str
    default_api_key: str
    judge_model: str
    embedding_model: str
    groq_api_key: str | None
    llama_guard_model: str
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    collection_name: str = "day24_rag"
    embedding_dim: int = 1536
    bm25_top_k: int = 8
    dense_top_k: int = 8
    hybrid_top_k: int = 10
    rerank_top_k: int = 5


def get_settings() -> Settings:
    missing = [name for name in ["DEFAULT_MODEL", "DEFAULT_BASE_URL", "DEFAULT_API_KEY", "JUDGE_MODEL"] if not os.getenv(name)]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")
    return Settings(
        default_model=os.environ["DEFAULT_MODEL"],
        default_base_url=os.environ["DEFAULT_BASE_URL"].rstrip("/"),
        default_api_key=os.environ["DEFAULT_API_KEY"],
        judge_model=os.environ["JUDGE_MODEL"],
        embedding_model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
        groq_api_key=os.getenv("GROQ_API_KEY") or None,
        llama_guard_model=os.getenv("LLAMA_GUARD_MODEL", "meta-llama/llama-guard-4-12b"),
        qdrant_host=os.getenv("QDRANT_HOST", "localhost"),
        qdrant_port=int(os.getenv("QDRANT_PORT", "6333")),
        collection_name=os.getenv("COLLECTION_NAME", "day24_rag"),
        embedding_dim=int(os.getenv("EMBEDDING_DIM", "1536")),
    )


def ensure_dirs() -> None:
    for path in [DATA_DIR, PHASE_A_DIR, PHASE_B_DIR, PHASE_C_DIR, PHASE_D_DIR, REPORT_DIR, ROOT_DIR / "scripts", ROOT_DIR / "tests", ROOT_DIR / "demo"]:
        path.mkdir(parents=True, exist_ok=True)
