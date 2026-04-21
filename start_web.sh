#!/bin/bash

# Set PYTHONPATH
export PYTHONPATH="$PWD/packages/ltx-pipelines/src:$PWD/packages/ltx-core/src"
echo "PYTHONPATH set to $PYTHONPATH"

# Loop to auto-restart the script on error
while true; do
    python web_ui_v4.py
    exit_code=$?
    echo "Script crashed with exit code $exit_code — restarting in 3 seconds..."
    sleep 3
done