"""Settings, read once from environment variables at start-up."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str = "data/jobs.db"
    worker_threads: int = 2
    max_attempts: int = 3
    llm_timeout_seconds: float = 5.0
    poll_seconds: float = 0.5
    # The lab has no real model server. These two set how the stand-in behaves.
    fake_llm_latency_seconds: float = 1.0
    fake_llm_error_rate: float = 0.0


def load() -> Settings:
    env = os.environ
    return Settings(
        db_path=env.get("DB_PATH", Settings.db_path),
        worker_threads=int(env.get("WORKER_THREADS", Settings.worker_threads)),
        max_attempts=int(env.get("MAX_ATTEMPTS", Settings.max_attempts)),
        llm_timeout_seconds=float(env.get("LLM_TIMEOUT_SECONDS", Settings.llm_timeout_seconds)),
        poll_seconds=float(env.get("POLL_SECONDS", Settings.poll_seconds)),
        fake_llm_latency_seconds=float(env.get("FAKE_LLM_LATENCY_SECONDS", Settings.fake_llm_latency_seconds)),
        fake_llm_error_rate=float(env.get("FAKE_LLM_ERROR_RATE", Settings.fake_llm_error_rate)),
    )
