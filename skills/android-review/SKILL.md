---
name: android-review
description: Use when reviewing Android or Kotlin code changes for best-practice compliance — checks architecture, module boundaries, Compose patterns, testing, and conventions against a Now-in-Android-derived checklist.
---

# Android Review

This is a domain-specific review layer; it does not replace general review processes (`requesting-code-review`, coderabbit, human review) — both can and should run on large PRs. This skill only checks conformance to the Android/Kotlin patterns codified in `references/checklist.md`; it does not check business logic correctness, security, or general code quality.

## Procedure

### 1. Determine scope

Figure out what to review, in this priority order:

- **Uncommitted diff:** `git diff HEAD` (or `git diff --stat HEAD` first to size it).
- **Branch diff:** `git diff main...HEAD` (or the repo's actual default branch) when the user refers to "this branch" or there's no uncommitted diff.
- **PR:** `gh pr diff <n>` when the user names a PR number or URL.

Ask the user only if the scope is genuinely ambiguous (e.g. no uncommitted changes, no clear branch, no PR mentioned). Otherwise pick the obvious scope and proceed.

### 2. Size the diff and choose inline vs. agent

Count changed lines (`git diff --stat` or equivalent for the chosen scope).

- **Diff < ~50 changed lines:** review inline. Read `references/checklist.md` (path relative to this skill) and walk the diff against every applicable entry.
- **Diff ≥ ~50 changed lines:** dispatch the `android-reviewer` agent (Agent tool). Pass it:
  - the scope command to run (e.g. `git diff main...HEAD`, `gh pr diff 42`), so it pulls the diff itself with full context rather than reviewing a pasted fragment.
  - an explicit instruction to read the checklist at `${CLAUDE_PLUGIN_ROOT}/skills/android-review/references/checklist.md` before reviewing.

The ~50-line threshold is a guideline, not a hard cutoff — prefer the agent for anything that touches multiple files or modules even if the raw line count is smaller, since cross-file/module-boundary checks need broader context than a single hunk.

### 3. Relay findings

Group every finding under exactly one of three headings: **Blocker**, **Should fix**, **Nit** — matching the checklist's severity vocabulary verbatim. Within each group, list findings in file order.

Each finding must include:
- the rule ID it violates (e.g. `ARCH-5`)
- `file:line`
- a one-sentence description of the defect
- a concrete fix (not just "fix this" — state what the corrected code should do)

If a default severity was raised or lowered, add a one-line justification (see the checklist's escalation note).

If there are no findings, say so plainly — do not manufacture nits to appear thorough.

## Notes

- Every finding must map to a rule ID in `references/checklist.md`. If something looks wrong but isn't on the checklist, mention it separately as a general observation, not as a checklist finding — this skill's scope is the checklist, not free-form review.
- Do not propose refactors outside the diff's scope.
