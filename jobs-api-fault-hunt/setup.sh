#!/bin/bash
# Background script of the warm-up: builds and starts the jobs API in /root/jobs-api.
# The intro's foreground script and the task step wait for /tmp/.lab-ready.
set -uo pipefail
exec >/tmp/lab-setup.log 2>&1
# Always release the waiting foreground script, even if the build fails.
trap 'touch /tmp/.lab-ready' EXIT
for _ in $(seq 60); do [ -f /root/jobs-api/docker-compose.yml ] && break; sleep 2; done
cd /root/jobs-api || exit 1
mkdir -p data
if ! docker compose version >/dev/null 2>&1; then
  apt-get update -qq && { apt-get install -y -qq docker-compose-plugin || apt-get install -y -qq docker-compose-v2; }
fi
docker compose build -q
# Leave the stack as a team member would find it, even if it doesn't come up.
docker compose up -d || true
