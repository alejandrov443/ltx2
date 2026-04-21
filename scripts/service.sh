#!/bin/bash
cd /c/LTX-2-OPTIMIZED/
export PYTHONPATH="$PWD/packages/ltx-pipelines/src:$PWD/packages/ltx-core/src"
python web_ui_v4.py
