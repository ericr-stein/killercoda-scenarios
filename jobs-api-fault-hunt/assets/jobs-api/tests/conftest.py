import pytest

from app.config import Settings
from app.store import JobStore


@pytest.fixture
def store(tmp_path):
    s = JobStore(str(tmp_path / "jobs.db"))
    s.init()
    return s


@pytest.fixture
def settings(tmp_path):
    return Settings(db_path=str(tmp_path / "jobs.db"), max_attempts=3, llm_timeout_seconds=1.0, poll_seconds=0.01)


class ScriptedLLM:
    """Test stand-in for the model client: plays back a list of answers or exceptions."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def summarise(self, text, timeout):
        self.calls += 1
        outcome = self.outcomes.pop(0) if self.outcomes else "summary"
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


@pytest.fixture
def scripted_llm():
    return ScriptedLLM
