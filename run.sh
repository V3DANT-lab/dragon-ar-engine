#!/usr/bin/env bash
# Launch the Kamehameha simulator using the project venv.
cd "$(dirname "$0")"
exec .venv/bin/python main.py "$@"
