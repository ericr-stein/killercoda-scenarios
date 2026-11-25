# Make the app work

Find out what is broken and fix it. Use `kubectl` only.
Think out loud: say what you check and why.

The app works when all of these hold:

- all pods in `transcribe` are running and ready, without new restarts;
- the frontend answers on NodePort 30080 of the node, and `/api/status` returns JSON;
- after a `POST` to `/api/jobs`, the `done` count in `/api/status` goes up within a few seconds.

Press `Check` when you think you are done.
