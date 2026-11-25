# The transcribe app

You have a one-node Kubernetes cluster and a terminal with `kubectl`.

A small app runs in the namespace `transcribe`:

- `frontend`: nginx. It serves the web page and passes `/api/` on to the API.
- `api`: a small Python service. It puts transcription jobs on a queue.
- `redis`: the queue.
- `worker`: takes jobs from the queue and "transcribes" them.

Users report that the app does not work.

Wait until the terminal says `Ready`, then start.
