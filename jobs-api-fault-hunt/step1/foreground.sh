#!/bin/bash
echo "Waiting for the build to finish..."
while [ ! -f /tmp/.lab-ready ]; do sleep 2; done
clear
grep -q "Built" /tmp/lab-setup.log || { echo "The build may have failed. Last lines of /tmp/lab-setup.log:"; tail -5 /tmp/lab-setup.log; }
echo "Ready. The app is in /root/jobs-api."
