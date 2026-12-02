#!/bin/bash
echo "Setting up the app, this takes about a minute..."
for _ in $(seq 1 90); do
  [ -f /tmp/.lab-ready ] && break
  sleep 2
done
if [ ! -f /tmp/.lab-ready ]; then
  echo "Setup timed out. Check /var/log/killercoda or reload the browser tab."
  exit 1
fi
clear
echo "Ready. The app runs in the namespace 'transcribe' (already your default)."
