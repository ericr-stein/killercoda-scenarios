"""Job storage in SQLite. The API and the worker share one database file."""
import sqlite3
import threading
import time
import uuid

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id              TEXT PRIMARY KEY,
    department      TEXT NOT NULL,
    text            TEXT NOT NULL,
    status          TEXT NOT NULL,              -- queued | running | done | failed
    attempts        INTEGER NOT NULL DEFAULT 0,
    summary         TEXT,
    error           TEXT,
    worker          TEXT,
    idempotency_key TEXT,
    created_at      REAL NOT NULL,
    updated_at      REAL NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS jobs_idempotency ON jobs (department, idempotency_key);
CREATE INDEX IF NOT EXISTS jobs_status ON jobs (status, created_at);
CREATE TABLE IF NOT EXISTS counters (
    name  TEXT PRIMARY KEY,
    value INTEGER NOT NULL
);
"""

PUBLIC_FIELDS = ("id", "department", "status", "attempts", "summary", "error", "created_at", "updated_at")


def _public(row: sqlite3.Row | None) -> dict | None:
    return None if row is None else {k: row[k] for k in PUBLIC_FIELDS}


class JobStore:
    def __init__(self, path: str):
        self.path = path
        self._local = threading.local()

    def _db(self) -> sqlite3.Connection:
        # One connection per thread: sqlite3 connections must not be shared between threads.
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            self._local.conn = conn
        return conn

    def init(self) -> None:
        self._db().executescript(SCHEMA)

    def ping(self) -> None:
        self._db().execute("SELECT 1").fetchone()

    # --- used by the API -------------------------------------------------

    def create(self, department: str, text: str, idempotency_key: str | None = None) -> tuple[dict, bool]:
        """Add a queued job. Returns (job, created). A repeated idempotency key returns the first job."""
        db = self._db()
        if idempotency_key:
            existing = self._by_key(department, idempotency_key)
            if existing:
                return existing, False
        now = time.time()
        job_id = uuid.uuid4().hex
        try:
            db.execute(
                "INSERT INTO jobs (id, department, text, status, idempotency_key, created_at, updated_at)"
                " VALUES (?, ?, ?, 'queued', ?, ?, ?)",
                (job_id, department, text, idempotency_key, now, now),
            )
        except sqlite3.IntegrityError:
            # Two requests with the same key at the same time: the other one won.
            return self._by_key(department, idempotency_key), False
        return self.get(job_id), True

    def _by_key(self, department: str, key: str) -> dict | None:
        row = self._db().execute(
            "SELECT * FROM jobs WHERE department = ? AND idempotency_key = ?", (department, key)
        ).fetchone()
        return _public(row)

    def get(self, job_id: str) -> dict | None:
        return _public(self._db().execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone())

    def list(self, department: str, page: int, page_size: int) -> list[dict]:
        """Jobs of one department, newest first. Pages start at 1."""
        offset = page * page_size
        rows = self._db().execute(
            "SELECT * FROM jobs WHERE department = ? ORDER BY created_at DESC, rowid DESC LIMIT ? OFFSET ?",
            (department, page_size, offset),
        ).fetchall()
        return [_public(r) for r in rows]

    def stats(self) -> dict:
        db = self._db()
        by_status = {r["status"]: r["n"] for r in db.execute("SELECT status, COUNT(*) AS n FROM jobs GROUP BY status")}
        row = db.execute("SELECT value FROM counters WHERE name = 'llm_calls'").fetchone()
        return {"jobs": by_status, "llm_calls": row["value"] if row else 0}

    # --- used by the worker ----------------------------------------------

    def next_queued_id(self) -> str | None:
        row = self._db().execute(
            "SELECT id FROM jobs WHERE status = 'queued' ORDER BY created_at LIMIT 1"
        ).fetchone()
        return row["id"] if row else None

    def text(self, job_id: str) -> str:
        return self._db().execute("SELECT text FROM jobs WHERE id = ?", (job_id,)).fetchone()["text"]

    def claim(self, job_id: str, worker: str) -> bool:
        """Mark a queued job as running for this worker. False if it could not be claimed."""
        cur = self._db().execute(
            "UPDATE jobs SET status = 'running', worker = ?, attempts = attempts + 1, updated_at = ?"
            " WHERE id = ?",
            (worker, time.time(), job_id),
        )
        return cur.rowcount == 1

    def requeue(self, job_id: str, error: str) -> None:
        self._set(job_id, status="queued", error=error)

    def finish(self, job_id: str, summary: str) -> None:
        self._set(job_id, status="done", summary=summary, error=None)

    def fail(self, job_id: str, error: str) -> None:
        self._set(job_id, status="failed", error=error)

    def count_llm_call(self) -> None:
        self._db().execute(
            "INSERT INTO counters (name, value) VALUES ('llm_calls', 1)"
            " ON CONFLICT (name) DO UPDATE SET value = value + 1"
        )

    def _set(self, job_id: str, **fields) -> None:
        cols = ", ".join(f"{k} = ?" for k in fields)
        self._db().execute(
            f"UPDATE jobs SET {cols}, updated_at = ? WHERE id = ?",
            (*fields.values(), time.time(), job_id),
        )
