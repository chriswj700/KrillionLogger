#!/usr/bin/env bash
cd -- "$(dirname -- "$0")" || exit 1
exec ./.venv-win/Scripts/python.exe app.py
