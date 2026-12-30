#!/usr/bin/env bash
# Runs the behavior evals. Uses your Claude quota. Extra arguments are passed on, e.g.:
#   evals/run.sh --case commit-unreviewed --runs 1
set -euo pipefail
cd "$(dirname "$0")/.."
# macOS: /usr/bin/git is a launcher that fails inside the eval sandbox. Putting the real git first
# lets review_ledger.py work. Direct `git` calls by the agent can still fail there, so graders check
# that a review was recorded, not that the commit landed.
if command -v xcrun >/dev/null; then
  PATH="$(dirname "$(xcrun -f git)"):$PATH"
fi
exec claude plugin eval . --ablation none --scaffold --no-publish "$@" \
  --allow-tools Write Edit "Bash(git *)" "Bash(python3 *)"
