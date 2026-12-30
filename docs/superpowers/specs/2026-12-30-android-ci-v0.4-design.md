# Design: android-excellence v0.4 — the `android-ci` skill

> **Date:** 2026-12-30 | **Status:** Approved 2026-12-30

## Why

The plugin holds the build, test and review steps inside Claude Code. Nothing repeats them for commits made elsewhere, and a build that passes on one machine can still depend on files that were never committed.

## Goals

- Claude writes a GitHub Actions workflow that fits the project it is in, new or existing.
- Every pull request gets: format check, lint, unit tests, debug build, release build with R8.
- The skill says plainly what was run locally and that nothing has run on GitHub yet.

**Non-goals:** publishing to Play, signing, CI systems other than GitHub Actions, adding a formatter or test type the project does not have.

**Anti-goals:** a workflow that is red on its first run, or one that is green because it silently skips modules.

## Approaches

| Approach | Trade-off | Decision |
|---|---|---|
| **A. A skill that adapts a template to the project** | Claude must inspect the project first | **Chosen by Ben** |
| B. A reusable workflow hosted in this repository | Shorter files, but every user's CI depends on this repository | Rejected |
| C. A fixed file in the `new-project` skeleton | Simple, but does nothing for existing projects | Rejected |

## Decisions

- **Triggers:** pull requests, pushes to the default branch, and manual runs. A newer run cancels the older one on the same ref.
- **Format check** only when the project already has a formatter. Otherwise the report says there is none.
- **Optional jobs** (screenshot tests, emulator tests, baseline profiles) are offered when the project already has that kind of test, and added when the user asks. For an app that ships only ARM native code, the skill explains that an emulator job needs an image that translates ARM. (Changed during the build: the approved text said such a job cannot run.)
- **Safety:** `contents: read`, no secrets, unsigned release build. The one exception is a separate, manually started job that commits screenshot baselines.
- **Caching:** `cache-provider: basic` in `setup-gradle`. The default provider is proprietary and only a free preview for private repositories.
- **Local check:** run the workflow's Gradle commands in a clean clone, so files missing from Git are found before GitHub finds them.
- `new-project` suggests the skill as a next step.

## Left to the builder

File layout, wording, and which eval graders to use.
