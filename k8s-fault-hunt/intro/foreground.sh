#!/bin/bash
echo "Setting up the app, this takes about a minute..."
while [ ! -f /tmp/.lab-ready ]; do sleep 2; done
clear
echo "Ready. The app runs in the namespace 'transcribe' (already your default)."
