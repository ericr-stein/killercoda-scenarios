def test_claim_marks_job_running(store):
    job, _ = store.create("tax", "some text")
    assert store.claim(job["id"], "w1")
    got = store.get(job["id"])
    assert got["status"] == "running"
    assert got["attempts"] == 1


def test_claim_is_exclusive(store):
    # Two workers poll at the same moment and both see the same queued job.
    job, _ = store.create("tax", "some text")
    seen_by_a = store.next_queued_id()
    seen_by_b = store.next_queued_id()
    assert seen_by_a == seen_by_b == job["id"]
    assert store.claim(seen_by_a, "worker-a")
    assert not store.claim(seen_by_b, "worker-b"), "a job must be claimed by one worker only"
    assert store.get(job["id"])["attempts"] == 1


def test_requeue_puts_job_back(store):
    job, _ = store.create("tax", "some text")
    store.claim(job["id"], "w1")
    store.requeue(job["id"], "LLMTimeout: slow")
    got = store.get(job["id"])
    assert got["status"] == "queued"
    assert store.next_queued_id() == job["id"]
