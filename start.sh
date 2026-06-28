#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PARENT_DIR="$(dirname "$SCRIPT_DIR")"

# Locate venv
if [ -x "/tmp/kilo/filemind-venv/bin/python" ]; then
    VENV_PYTHON="/tmp/kilo/filemind-venv/bin/python"
elif [ -x "$SCRIPT_DIR/.venv/bin/python" ]; then
    VENV_PYTHON="$SCRIPT_DIR/.venv/bin/python"
else
    VENV_PYTHON="$(command -v python3)"
fi

# Ensure dependencies
if ! "$VENV_PYTHON" -c "import click,rich,sqlalchemy" >/dev/null 2>&1; then
    echo "Missing dependencies, installing..."
    "$VENV_PYTHON" -m pip install -r "$PARENT_DIR/requirements.txt"
fi

export PYTHONPATH="$PARENT_DIR"
exec "$VENV_PYTHON" -m filemind "$@"
