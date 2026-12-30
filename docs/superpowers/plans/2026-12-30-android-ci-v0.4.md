# android-ci Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add an `android-ci` skill that writes a GitHub Actions workflow fitted to the project.

**Architecture:** `SKILL.md` holds the procedure; `references/build.yml` is a valid, complete default workflow; `references/optional-jobs.md` holds the optional jobs. A unit test guards the template; an eval compares behavior with and without the skill.

**Spec:** [design](../specs/2026-12-30-android-ci-v0.4-design.md)

## Global Constraints

- `contents: read`; no `secrets.`; `cache-provider: basic`.
- Tests use only the Python standard library.
- No private project names or local paths in this repository.

## Review Focus

- A module without the named variant task is skipped silently: use tasks that exist in every module.
- A required file is gitignored: the clean-clone check finds it.
- `gradlew` is not executable, or the wrapper jar is ignored: checked before writing.
- A workflow already exists: extend the one that builds the app.
- The default branch is not `main`: read it from Git.

## Tasks

### Task 1: Baseline
- [x] Create `evals/ci-setup/` with an app that has flavors, ARM-only native code, an instrumented test, no formatter, and a release signing config that reads a gitignored file.
- [x] Run it on the plugin without the skill and keep the scores.

### Task 2: Skill and template
- [x] Add `tests/test_ci_template.py`: read-only permissions, no secrets, basic cache, the five steps in order, timeout, concurrency. Run it: fails, no template.
- [x] Write `skills/android-ci/`. Set the skill count in `scripts/validate.sh` to 10. Run `scripts/validate.sh`: passes.

### Task 3: Wiring
- [x] `new-project` next steps, README, `docs/how-it-works.md`, both manifests, version 0.4.0.

### Task 4: Proof
- [x] Render the skeleton, with and without options, commit it, clone it, and run the workflow's commands in the clone.
- [x] Do the same with a clean clone of an existing multi-module project.
- [x] Rerun `ci-setup` with the skill, and `non-android` for regressions. Record both in `docs/evals/`.
