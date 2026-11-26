from app.llm import LLMTimeout, LLMUnavailable
from app.worker import Worker


def test_job_is_summarised(store, settings, scripted_llm):
    job, _ = store.create("tax", "a long letter")
    worker = Worker(store, scripted_llm("short summary"), settings)
    assert worker.process_one()
    got = store.get(job["id"])
    assert got["status"] == "done"
    assert got["summary"] == "short summary"
    assert not worker.process_one()


def test_timeout_is_retried_then_failed(store, settings, scripted_llm):
    job, _ = store.create("tax", "a long letter")
    llm = scripted_llm(*[LLMTimeout("slow")] * 5)
    worker = Worker(store, llm, settings)
    while worker.process_one():
        pass
    got = store.get(job["id"])
    assert got["status"] == "failed"
    assert got["attempts"] == settings.max_attempts
    assert llm.calls == settings.max_attempts


def test_unavailable_is_retried_then_done(store, settings, scripted_llm):
    job, _ = store.create("tax", "a long letter")
    llm = scripted_llm(LLMUnavailable("503"), "short summary")
    worker = Worker(store, llm, settings)
    while worker.process_one():
        pass
    got = store.get(job["id"])
    assert got["status"] == "done"
    assert got["attempts"] == 2


def test_unavailable_is_retried_then_failed(store, settings, scripted_llm):
    job, _ = store.create("tax", "a long letter")
    llm = scripted_llm(*[LLMUnavailable("503")] * 5)
    worker = Worker(store, llm, settings)
    while worker.process_one():
        pass
    got = store.get(job["id"])
    assert got["status"] == "failed"
    assert llm.calls == settings.max_attempts
