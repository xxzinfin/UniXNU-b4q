#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin
unset PYTHONOPTIMIZE PYTHONHOME PYTHONPATH CPATH C_INCLUDE_PATH
mkdir -p build/dp/checks
{
  shasum -a 256 --check --quiet external-display/source-inputs.sha256
  python3 -B external-display/verify_sources.py
  python3 -B external-display/preflight.py
  python3 -B external-display/extract_providers.py
  python3 -B external-display/compare.py
  python3 -B external-display/check_exports.py
  python3 -B external-display/dwc_check.py
  python3 -B external-display/provider_check.py
  python3 -B external-display/check_declarations.py
  python3 -B external-display/evidence_test.py
  echo "Offline source checks completed. This does not produce installable modules."
} 2>&1 | tee build/dp/checks/run.log
