#!/usr/bin/env bash
cd "$(dirname "$0")"
export PYTHONPATH="${PWD}/.local-pip:${PWD}:${PYTHONPATH}"
exec python3 main.py "$@"