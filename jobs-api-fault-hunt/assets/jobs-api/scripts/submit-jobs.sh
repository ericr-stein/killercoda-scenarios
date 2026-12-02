#!/bin/bash
# Submits N jobs (default 12) for three departments to the API on localhost:8000.
set -euo pipefail
n=${1:-12}
for i in $(seq 1 "$n"); do
  dept=$(printf 'tax\nhealth\nschools' | sed -n "$(( (i % 3) + 1 ))p")
  curl -sS --max-time 5 -X POST localhost:8000/v1/jobs -H 'Content-Type: application/json' \
    -d "{\"department\": \"$dept\", \"text\": \"Letter $i: a citizen asks about the new opening hours of the office and wants a reply by Friday.\"}"
  echo
done
