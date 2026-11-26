"""Client for the language model that writes the summaries.

The lab has no model server, so FakeLLM stands in for it. It behaves like
the real one: it is slow, it can time out, and now and then it is unavailable.
"""
import random
import time


class LLMError(Exception):
    """Any failure of the model server."""


class LLMTimeout(LLMError, TimeoutError):
    """The model server did not answer in time."""


class LLMUnavailable(LLMError):
    """The model server answered 503 (overloaded or restarting)."""


class FakeLLM:
    def __init__(self, latency_seconds: float = 1.0, error_rate: float = 0.0, rng: random.Random | None = None):
        self.latency_seconds = latency_seconds
        self.error_rate = error_rate
        self.rng = rng or random.Random()

    def summarise(self, text: str, timeout: float) -> str:
        if self.rng.random() < self.error_rate:
            raise LLMUnavailable("model server returned 503")
        if self.latency_seconds > timeout:
            time.sleep(timeout)
            raise LLMTimeout(f"no answer after {timeout:.1f}s")
        time.sleep(self.latency_seconds)
        words = text.split()
        return " ".join(words[:12]) + (" ..." if len(words) > 12 else "")
