#!/bin/bash
cd "$(dirname "$0")" || exit 1
exec /opt/homebrew/bin/python3 -B tools/inspect_phone.py
