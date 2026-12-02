#!/bin/sh
echo "Setting up the app, this takes about a minute..."
for _ in $(seq 1 90); do
  [ -f /tmp/.lab-ready ] && break
  sleep 2
done
if [ ! -f /tmp/.lab-ready ]; then
  echo "Setup timed out. Check /tmp/lab-setup.log or reload the browser tab."
  exit 1
fi
clear
if [ -f /tmp/.lab-setup-ok ]; then
  echo "Ready. The app runs in the namespace 'transcribe' (already your default)."
else
  echo "Setup may have failed. Last lines of /tmp/lab-setup.log:"
  tail -n 10 /tmp/lab-setup.log 2>/dev/null || true
fi
