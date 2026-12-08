#!/usr/bin/env bash
set -euo pipefail

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

if command -v uv >/dev/null 2>&1 && [ -f "pyproject.toml" ]; then
    if [ -f "uv.lock" ]; then
        uv sync --frozen
        exec uv run --frozen fanfilm-tui "$@"
    fi
    uv sync
    exec uv run fanfilm-tui "$@"
fi

if [ ! -d ".venv" ]; then
    echo "Tworzenie izolowanego środowiska wirtualnego (venv)..."
    python3 -m venv .venv
    echo "Instalowanie zależności..."
    .venv/bin/pip install -U pip
    .venv/bin/pip install .
fi

exec .venv/bin/python fanfilm_tui.py "$@"
