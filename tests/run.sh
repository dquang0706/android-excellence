#!/usr/bin/env bash
# Runs each test file in its own process, in parallel. PYTHON picks the interpreter.
set -euo pipefail
cd "$(dirname "$0")"
printf '%s\n' test_*.py | xargs -P 4 -n 1 "${PYTHON:-python3}"
echo "ALL TESTS PASSED"
