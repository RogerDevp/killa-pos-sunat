#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
    if command -v uv >/dev/null; then
        uv venv --seed --python 3.12 .venv
    else
        python3 -m venv .venv
    fi
fi
if [ ! -f .venv/listo ] || [ requirements.txt -nt .venv/listo ]; then
    .venv/bin/python -m pip install -r requirements.txt
    touch .venv/listo
fi
exec .venv/bin/python app.py --abrir "$@"
