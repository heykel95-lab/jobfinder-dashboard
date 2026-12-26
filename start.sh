#!/bin/sh
# Mac and Linux. Missing Python is downloaded into this folder (.tools), nothing is installed system-wide.
cd "$(dirname "$0")" || exit 1
failed() { echo "The setup did not finish. Check your internet connection and start again."; echo "If it still fails, install Python yourself: https://www.python.org/downloads/"; exit 1; }
own_python() {
  echo "Getting Python for JobFinder..."
  export UV_INSTALL_DIR="$PWD/.tools" UV_PYTHON_INSTALL_DIR="$PWD/.tools/python" UV_CACHE_DIR="$PWD/.tools/cache" UV_NO_MODIFY_PATH=1
  url=https://astral.sh/uv/0.14.0/install.sh
  [ -x .tools/uv ] || { if command -v curl >/dev/null; then curl -LsSf $url; else wget -qO- $url; fi; } | sh >/dev/null 2>&1
  rm -rf .venv
  .tools/uv venv -q --seed --managed-python --python 3.13 .venv
}
if ! .venv/bin/python -c "import sys" 2>/dev/null; then
  echo "First start: setting up JobFinder. This takes a minute or two..."
  rm -rf .venv
  if [ -z "$JOBFINDER_OWN_PYTHON" ] && python3 -c "import sys; sys.exit(sys.version_info < (3, 10))" 2>/dev/null && python3 -m venv .venv 2>/dev/null; then :; else own_python || failed; fi
fi
if ! cmp -s requirements.txt .venv/installed.txt; then
  .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt || failed
  cp requirements.txt .venv/installed.txt
fi
exec .venv/bin/python -m jobfinder "$@"
