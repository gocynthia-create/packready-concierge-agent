"""Runtime configuration for PackReady Concierge Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    app_name: str = "packready_concierge"
    model_name: str = os.getenv("MODEL_NAME", "gemini-2.5-flash")
    memory_db_path: Path = Path(os.getenv("MEMORY_DB_PATH", "./data/packready_memory.db"))
    output_dir: Path = Path(os.getenv("OUTPUT_DIR", "./outputs"))
    trace_dir: Path = Path(os.getenv("TRACE_DIR", "./traces"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    max_revision_loops: int = int(os.getenv("MAX_REVISION_LOOPS", "2"))
    max_session_turns: int = int(os.getenv("MAX_SESSION_TURNS", "12"))


def get_settings() -> Settings:
    """Return a fresh Settings snapshot reflecting current environment variables."""
    return Settings(
        model_name=os.getenv("MODEL_NAME", "gemini-2.5-flash"),
        memory_db_path=Path(os.getenv("MEMORY_DB_PATH", "./data/packready_memory.db")),
        output_dir=Path(os.getenv("OUTPUT_DIR", "./outputs")),
        trace_dir=Path(os.getenv("TRACE_DIR", "./traces")),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        max_revision_loops=int(os.getenv("MAX_REVISION_LOOPS", "2")),
        max_session_turns=int(os.getenv("MAX_SESSION_TURNS", "12")),
    )
