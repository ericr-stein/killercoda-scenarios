# Summary jobs API

Departments send texts to this service. A worker has a language model summarise each text, and the department fetches the summary later.

## Parts

- `app/main.py`: the HTTP API (FastAPI). It takes jobs and answers questions about them.
- `app/worker.py`: the worker. It runs as its own process with a few threads, takes queued jobs and calls the model.
- `app/store.py`: the jobs table in SQLite. The API and the worker share the database file in `data/`.
- `app/llm.py`: the model client. There is no real model server here, so a stand-in answers slowly and sometimes fails.
- `app/config.py`: settings from environment variables.
- `tests/`: the test suite (pytest).

## API

| Method and path | What it does |
|---|---|
| `POST /v1/jobs` | Submit `{"department": "tax", "text": "..."}`. Returns `202` and the job. An `Idempotency-Key` header makes a retry return the same job. |
| `GET /v1/jobs/{id}` | One job, with its status: `queued`, `running`, `done` or `failed`. |
| `GET /v1/jobs?department=tax&page=1&page_size=20` | The jobs of one department, newest first. Pages start at 1. |
| `GET /v1/stats` | Jobs per status, and how often the model was called. |
| `GET /health` | `{"status": "ok"}` when the API can read the database. |

## Commands

```
docker compose up -d --build                         # start API and worker
docker compose ps -a                                 # state of the containers
docker compose logs -f worker                        # follow the worker's log
docker compose run --rm --no-deps api python -m pytest -q   # run the tests
docker compose restart api                           # restart a service after code edits
./scripts/submit-jobs.sh 12                          # send 12 jobs
curl -s localhost:8000/v1/stats                      # jobs per status
```
