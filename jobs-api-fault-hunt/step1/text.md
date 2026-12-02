# Find and fix the problems

The summary jobs API in `/root/jobs-api` lets departments send texts to be summarised by a language model. The API takes the jobs, and a separate worker process does the work. There is no real model here: a stand-in answers after a second and sometimes fails, the way a busy model server does.

The team reports these problems:

- Jobs stay `queued` and are never done.
- Some tests fail.
- The job list of a department looks empty, even when jobs exist.
- Now and then a job is summarised twice, and the model is called more often than it should be.

Please look for the causes and fix what you can. Think out loud as you go: we're more interested in how you look than in how many you fix. You don't need to finish everything. You may change code, tests and configuration.

First go to the app's folder:

`cd /root/jobs-api`{{exec}}

Useful commands from there:

```
docker compose ps -a
docker compose logs api worker
docker compose run --rm --no-deps api python -m pytest -q
docker compose up -d
docker compose restart api
./scripts/submit-jobs.sh 12
curl -s localhost:8000/v1/stats
```

The code is mounted into the containers. After a change to the code, restart the running service (or run `docker compose up -d`). After a change to `docker-compose.yml`, run `docker compose up -d`. After a change to `Dockerfile`, run `docker compose up -d --build`.
