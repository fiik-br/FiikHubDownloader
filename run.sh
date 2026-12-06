#!/usr/bin/env bash
# Executa o aplicativo usando o Python correto (venv ou sistema).
cd "$(dirname "${BASH_SOURCE[0]}")"
if [ -x .venv/bin/python ]; then
    exec .venv/bin/python app.py
else
    exec python3 app.py
fi
