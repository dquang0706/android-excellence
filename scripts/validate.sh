#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
fail=0
python3 -m json.tool .claude-plugin/plugin.json >/dev/null
python3 -m json.tool .claude-plugin/marketplace.json >/dev/null
for f in skills/*/SKILL.md; do
  head -1 "$f" | grep -qx -- '---' || { echo "FAIL frontmatter: $f"; fail=1; }
  grep -q '^name: ' "$f" || { echo "FAIL name: $f"; fail=1; }
  grep -q '^description: Use when' "$f" || { echo "FAIL description: $f"; fail=1; }
done
[ "$(ls skills | wc -l)" -eq 8 ] || { echo "FAIL: expected 8 skills"; fail=1; }
[ -f agents/android-reviewer.md ] || { echo "FAIL: agent missing"; fail=1; }
grep -q 'skills/android-review/references/checklist.md' agents/android-reviewer.md || { echo "FAIL: agent checklist path"; fail=1; }
[ -f skills/android-review/references/checklist.md ] || { echo "FAIL: checklist missing"; fail=1; }
! grep -rn '~/Documents\|/Users/' skills/ agents/ || { echo "FAIL: local path leaked"; fail=1; }
[ $fail -eq 0 ] && echo "ALL CHECKS PASSED"
exit $fail
