#!/bin/bash
# Passes when the app answers through the frontend NodePort and a job gets done.
set -e
IP=$(kubectl get node -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
URL="http://$IP:30080"
before=$(curl -sf --max-time 5 "$URL/api/status" | sed -n 's/.*"done": *\([0-9]*\).*/\1/p')
[ -n "$before" ]
curl -sf --max-time 5 -X POST "$URL/api/jobs" >/dev/null
for _ in $(seq 1 15); do
  now=$(curl -sf --max-time 5 "$URL/api/status" | sed -n 's/.*"done": *\([0-9]*\).*/\1/p')
  [ -n "$now" ] && [ "$now" -gt "$before" ] && exit 0
  sleep 1
done
exit 1
