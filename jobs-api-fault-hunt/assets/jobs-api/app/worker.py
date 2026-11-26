"""Background worker: takes queued jobs and has the model summarise them.

Run it as its own process: python -m app.worker
"""
import logging
import signal
import threading

from app import config
from app.llm import FakeLLM
from app.store import JobStore

log = logging.getLogger("worker")


class Worker:
    def __init__(self, store: JobStore, llm, settings: config.Settings, name: str = "worker-0"):
        self.store = store
        self.llm = llm
        self.settings = settings
        self.name = name

    def process_one(self) -> bool:
        """Claim and process one queued job. Returns False when there was nothing to do."""
        job_id = self.store.next_queued_id()
        if job_id is None:
            return False
        if not self.store.claim(job_id, self.name):
            return True  # another worker was faster
        job = self.store.get(job_id)
        log.info("%s: summarising job %s (attempt %d of %d)",
                 self.name, job_id, job["attempts"], self.settings.max_attempts)
        self.store.count_llm_call()
        try:
            summary = self.llm.summarise(self.store.text(job_id), timeout=self.settings.llm_timeout_seconds)
        except TimeoutError as err:
            self._retry_or_fail(job, err)
            return True
        self.store.finish(job_id, summary)
        log.info("%s: job %s done", self.name, job_id)
        return True

    def _retry_or_fail(self, job: dict, err: Exception) -> None:
        if job["attempts"] >= self.settings.max_attempts:
            self.store.fail(job["id"], f"{type(err).__name__}: {err}")
            log.error("%s: job %s failed after %d attempts: %s", self.name, job["id"], job["attempts"], err)
        else:
            self.store.requeue(job["id"], f"{type(err).__name__}: {err}")
            log.warning("%s: job %s will be retried: %s", self.name, job["id"], err)

    def run_forever(self, stop: threading.Event) -> None:
        while not stop.is_set():
            if not self.process_one():
                stop.wait(self.settings.poll_seconds)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    settings = config.load()
    store = JobStore(settings.db_path)
    store.init()
    llm = FakeLLM(settings.fake_llm_latency_seconds, settings.fake_llm_error_rate)

    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())

    threads = []
    for i in range(settings.worker_threads):
        worker = Worker(store, llm, settings, name=f"worker-{i}")
        t = threading.Thread(target=worker.run_forever, args=(stop,), name=f"worker-{i}")
        t.start()
        threads.append(t)
    log.info("started %d worker threads", len(threads))
    for t in threads:
        t.join()
    log.info("stopped")


if __name__ == "__main__":
    main()
