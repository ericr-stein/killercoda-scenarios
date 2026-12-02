#!/bin/bash
echo "Waiting for the build to finish..."
for _ in $(seq 1 150); do
  [ -f /tmp/.lab-ready ] && break
  sleep 2
done
if [ ! -f /tmp/.lab-ready ]; then
  echo "Setup timed out. Check /tmp/lab-setup.log or reload the browser tab."
  exit 1
fi
clear
[ -f /tmp/.lab-build-ok ] || { echo "The build may have failed. Last lines of /tmp/lab-setup.log:"; tail -10 /tmp/lab-setup.log; }
echo "Ready. The app is in /root/jobs-api."
