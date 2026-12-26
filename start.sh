#!/bin/sh
# Mac and Linux: sh start.sh
cd "$(dirname "$0")" || exit 1
[ -x .venv/bin/python ] || python3 -m venv .venv || { echo "Python 3.10 or newer is needed: https://www.python.org/downloads/"; exit 1; }
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt || exit 1
exec .venv/bin/python -m jobfinder "$@"
