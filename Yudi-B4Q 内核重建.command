#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
p=sources/b4q-macos/b4q
shasum -a 256 -c "$p/sources.sha256"
bash "$p/kernel.sh"
bash "$p/check.sh"
