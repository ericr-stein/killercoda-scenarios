# Make the app work

A small app now runs in the namespace `transcribe` (already your default namespace):

- `frontend`: nginx. It serves the web page and passes `/api/` on to the API.
- `api`: a small Python service. It puts transcription jobs on a queue.
- `redis`: the queue.
- `worker`: takes jobs from the queue and "transcribes" them.

Users report that the app does not work. Find out what is broken and fix it with `kubectl`. There may be more than one problem.

Wait until the terminal says `Ready`, then start.

The app works when all of these hold:

- all pods in `transcribe` are running and ready, without new restarts;
- the frontend answers on NodePort 30080 of the node, and `/api/status` returns JSON;
- after a `POST` to `/api/jobs`, the `done` count in `/api/status` goes up within a few seconds.

Press `Check` when you think you're done.
