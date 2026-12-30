---
name: android-review
description: Use when reviewing Android or Kotlin code changes, before committing Kotlin files, or when a commit was blocked for missing review — checks architecture, module boundaries, Compose patterns, testing, and conventions against a Now-in-Android-derived checklist and records which file contents were reviewed.
---

# Android Review

This is a domain-specific review layer; it does not replace general review processes (`requesting-code-review`, coderabbit, human review) — both can and should run on large PRs. This skill only checks conformance to the Android/Kotlin patterns codified in `references/checklist.md`; it does not check business logic correctness, security, or general code quality.

## Scope

- **Default — uncommitted changes:** every changed Kotlin file, **including untracked files**, which `git diff HEAD` omits. Follow the full procedure below.
- **Branch or PR:** `git diff main...HEAD` (or the repo's actual default branch) or `gh pr diff <n>`, when the user names one. Do steps 3–4 only: the ledger covers uncommitted changes, so do not take or approve a snapshot.

Ask the user only if the scope is genuinely ambiguous. Otherwise pick the obvious scope and proceed.

## Procedure

### 1. Format

Run the project's formatter if it has one (e.g. `./gradlew spotlessApply`; check `CLAUDE.md`). Formatting after the review changes the files and invalidates it.

### 2. Take a snapshot

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/review_ledger.py" snapshot
```

It prints a snapshot ID and the files to review. If other agents are editing the same checkout, add the paths you changed (`snapshot <path>...`) so you review only your own files.

### 3. Review every file in the snapshot

Choose the reviewer:

- **You are a subagent:** always review inline.
- **Main session, under ~50 changed lines in one module:** review inline.
- **Otherwise:** dispatch the `android-excellence:android-reviewer` agent (Agent tool). Pass the scope command (e.g. `git diff HEAD`; none if the repository has no commits yet), the snapshot's file list, and an instruction to read `${CLAUDE_PLUGIN_ROOT}/skills/android-review/references/checklist.md` first.

Inline means: read `references/checklist.md`, then check each changed file against every applicable entry. Read untracked files in full.

### 4. Report and fix findings

Group every finding under exactly one of three headings: **Blocker**, **Should fix**, **Nit** — matching the checklist's severity vocabulary verbatim. Within each group, list findings in file order. Each finding must include:

- the rule ID it violates (e.g. `ARCH-5`)
- `file:line`
- a one-sentence description of the defect
- a concrete fix (state what the corrected code should do)

If a default severity was raised or lowered, add a one-line justification (see the checklist's escalation note). If there are no findings, say so plainly — do not manufacture nits to appear thorough.

Fix every Blocker. Fix each "Should fix", or tell the user why it stays.

### 5. Approve the snapshot

Once no Blocker remains:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/review_ledger.py" approve <id>
```

Approving states that every file in the snapshot was read against the checklist. Never approve files nobody read.

### 6. Repeat for changed files

If `approve` lists files under `needs another look:`, they changed since the snapshot, usually because you fixed a finding. Repeat from step 2, reviewing only those files, until nothing is listed.

## Notes

- Every finding must map to a rule ID in `references/checklist.md`. If something looks wrong but isn't on the checklist, mention it separately as a general observation, not as a checklist finding.
- Do not propose refactors outside the diff's scope.
- Runtime behavior is not covered here. `android-verify` comes before this skill.
