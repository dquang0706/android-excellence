# Design: android-excellence v0.2 — workflow enforcement

> **Date:** 2026-12-30 | **Status:** Approved 2026-12-30
> **Builds on:** [v0.1 design](2026-07-08-android-excellence-plugin-design.md)
> **Out of scope, planned next:** v0.3 content refresh, v0.4 CI/CD (§10)

## 1. Why

v0.1 describes a workflow and relies on the model to remember it. In use, steps get skipped:

- Subagents edit Kotlin without loading any Android skill, because nothing in their prompt mentions one.
- Skills described as "auto-triggered" are not reliably loaded.
- In long sessions, and after compaction, a review covers early code and not the code that is committed.
- Instructions can conflict, for example when a project's `CLAUDE.md` and `android-review` disagree about when to dispatch `android-reviewer`. The model then has to pick which one to break.

## 2. Goals and non-goals

**Goals**

1. Android rules reach the main session and every code-writing subagent, including after compaction.
2. Kotlin code that has not been reviewed in its current form does not get committed by accident.
3. "Done" means the changed flow was exercised, or the report says plainly that it was not.
4. Compliance is measured before and after, not guessed.

**Non-goals**

- Stopping a model that deliberately records a false review. The gate prevents forgetting, not cheating.
- Gating commits made outside Claude Code, or `git merge`, `rebase` and `cherry-pick`.
- New knowledge skills, bundled MCP servers, or CI for user projects.
- Replacing superpowers. It still decides *when* to plan, debug and test.

**Anti-goals:** hooks that slow every tool call, hooks that fire in non-Android repositories, and ceremony on one-line fixes.

## 3. Approaches considered

| Approach | Trade-off | Decision |
|---|---|---|
| A. Shorter instructions only | Quick, but still depends on memory. | Rejected |
| **B. Shorter instructions + hooks at three checkpoints** | Needs scripts and tests. Plugin hooks also run inside subagents. | **Chosen by Ben** |
| C. A hook-enforced state machine for every step | Strictest, but obstructs small fixes, measurements and experiments. | Rejected |

## 4. The workflow: three checkpoints

| Checkpoint | Rule | Enforcement |
|---|---|---|
| 1. **Load** | Load the matching skill before editing Kotlin or Gradle Kotlin files. | Rules card + reminder |
| 2. **Verify** | Build and test. Exercise the changed flow when §6.2 requires it. | `android-verify` skill |
| 3. **Review** | Format, then review the final content of each changed file before committing. | Commit gate (blocks) |

Everything else in the v0.1 flow (brainstorming, planning, `new-feature`) becomes guidance for choosing how to start, not a mandatory step.

Formatting runs once, **before** review. Formatting afterwards would change the reviewed files and invalidate the review. Hooks never run Gradle.

## 5. Hooks

### 5.1 Files

```
hooks/hooks.json            # event wiring
hooks/core-rules.md         # rules card, the only text the hooks inject at start
scripts/ae_hook.py          # entry point: ae_hook.py <event>
scripts/review_ledger.py    # snapshot / approve / check
tests/                      # unittest, no third-party packages
```

Python 3 standard library only; `scripts/validate.sh` already needs Python 3. Hooks use exec form with `${CLAUDE_PLUGIN_ROOT}`.

**Common behavior**

- Read JSON from stdin and use its `cwd`, not the directory where the session started.
- Do nothing unless the repository is an Android project: `settings.gradle` or `settings.gradle.kts` at the root, and `com.android` in a Gradle build file or version catalog. Cache the answer per session.
- **Fail open.** An internal error lets the action continue. A broken hook must not stop work.

### 5.2 Rules card — `SessionStart`, `SubagentStart`

Injects `core-rules.md`: the three checkpoints, a file-to-skill map, and about ten Blocker-level rules by ID. Target 40 lines; the platform cap is 10,000 characters.

- `SessionStart` runs for every source, including `compact`, so the card survives compaction.
- `SubagentStart` skips `Explore`, `Plan` and `android-reviewer`, which do not write code.
- `checklist.md` remains the source of truth. `validate.sh` fails if the card cites a rule ID the checklist does not contain.

### 5.3 Skill reminder — `PreToolUse` on `Edit|Write`

When a `.kt` or `.kts` file is edited and the matching skill has not been loaded, add a one-line reminder.

| File | Skill |
|---|---|
| `*.gradle.kts` | `android-modularization` |
| Under `test/` or `androidTest/` | `android-testing` |
| Contains `@Composable` | `android-compose` |
| Name ends in `ViewModel`, `Repository`, `UseCase`, `DataSource` or `Dao` | `android-architecture` |
| Any other `.kt` | `kotlin-conventions` |

First match wins, so one edit produces at most one reminder. Each skill is mentioned once per agent context. The card tells the model to load `kotlin-conventions` for all Kotlin work.

A `PostToolUse` hook on `Skill` records loaded skills in `${CLAUDE_PLUGIN_DATA}`, keyed by session ID and agent ID. Compaction clears the main session's record, because the skill text may be gone.

**Known limits:** the reminder arrives with the edit's result, not before it. Edits made through shell commands bypass it; the commit gate still catches those files.

**Escalation rule:** if the evals miss their target (§8), change this hook to deny the first unmatched edit once, with the skill name as the reason. Do not add more prose.

### 5.4 Commit gate — `PreToolUse` on `Bash`, filtered to `git`

**Ledger.** Reviewed content is stored as `path + git blob hash` in `<git-common-dir>/android-excellence/reviewed`. It is never committed. Hashing content rather than diffs means:

- one review covers several small commits;
- editing a file after review makes only that file unreviewed;
- reviews carry across worktrees, branch switches and sessions.

**Recording a review**

1. `review_ledger.py snapshot` records the current hashes of all changed `.kt` and `.kts` files, including untracked files, and prints an ID.
   It accepts paths, for agents that share a checkout.
2. The review runs.
3. `review_ledger.py approve <id>` records only files whose content still matches the snapshot. It lists the rest as needing another look.

This catches code changed while fixing findings.

**Decision for `git commit`**

| Situation | Result |
|---|---|
| No `.kt` or `.kts` files involved | Allow |
| Every involved file is in the ledger, or is deleted | Allow |
| A merge, cherry-pick, revert or rebase is in progress | Allow |
| The command runs a formatter and then stages Kotlin | **Deny**: format first |
| Some files are not reviewed | **Deny**, listing the files and the next step |
| Command starts with `AE_SKIP_REVIEW=1` | **Ask** the user through the permission prompt |
| Repository cannot be determined from the command | Allow, with a reminder |

*Files involved:* for a plain `git commit`, the staged files and their staged content. Staging in the same command has not happened yet when the hook runs, so the gate works out what it would add:

| Command | Also checked |
|---|---|
| `git add <literal paths>` | Changed Kotlin files at or below those paths |
| `git add -A`, globs, variables, `xargs git add` | Every changed Kotlin file |
| `git add -u`, `git commit -a` | Changed tracked Kotlin files |
| `git commit -- <paths>` | Only changed Kotlin files at or below those paths; the index is ignored |

*Changed after the branch review:* the approved text checked every changed Kotlin file in all of these cases. That blocked documentation commits because of unrelated work in progress, and pushed agents sharing a checkout to approve each other's files.

The parser handles `cd <dir> && git …`, `git -C <dir> …`, chained commands and `--amend`.

**Commit check — `PostToolUse` on `Bash`.** The gate cannot see content that the same command writes, such as a heredoc or `sed` followed by `git commit`. After the command, a second hook compares the Kotlin files in the new commits with the ledger and tells the model which were not reviewed. It reports each commit once and cannot undo it. Added after the branch review.

The skip exists for experiments and work-in-progress commits. It asks the user, so the model cannot waive the review alone.

## 6. Skills and agent

### 6.1 `android-review` (changed)

1. Run the project's formatter if it has one.
2. Take the snapshot.
3. Choose the reviewer:
   - **Inside a subagent:** always inline.
   - **Main session, under ~50 changed lines in one module:** inline.
   - **Otherwise:** dispatch `android-reviewer`.
4. Fix Blockers. Fix each "Should fix" or report it to the user.
5. Once no Blocker remains, approve the snapshot. The script records the unchanged files and lists every file that changed since.
6. For the listed files only, repeat from step 2 until the list is empty.

Reviewing a PR or a committed branch does not touch the ledger. `android-reviewer` stays read-only and never approves.

With `subagent-driven-development`, each implementer reviews inline before its own commit. The independent task reviews and the final whole-branch review still run.

### 6.2 `android-verify` (new)

Answers one question: does the changed behavior work in the running app?

| Change | Required check |
|---|---|
| Any Kotlin | Build and unit tests for affected modules |
| UI, navigation, DI, permissions, services, storage, or a contract between modules | The above, plus exercise the flow on an emulator |
| JNI, serialization, reflection, or R8 rules | The above, plus a release build |
| Manifest | The above, plus inspect the **merged** manifest |

**Procedure:** find the commands in the project's `CLAUDE.md`; build; launch; drive the changed flow; read the UI tree; check logcat for crashes; report.

- **Tools:** the `android` CLI when present (`run`, `layout`, `screen`), otherwise `adb`.
- **Device safety:** prefer an emulator. Use a physical device only when the user asks. Never uninstall the app or clear its data without asking.
- **Report:** what was run, what was observed, and what was **not** verified. With no device available, say "not verified at runtime"; never imply otherwise.

This checkpoint is not hook-enforced in v0.2. Whether a change needs a device is a judgment, and a hard gate would block legitimate work. The commit gate's denial message mentions it.

### 6.3 Other edits

- **`new-feature`:** describe it as scaffolding for a new module only, and end with checkpoints 2 and 3.
- **Knowledge skills:** tighten the five descriptions around file types and user phrasing. Rule content stays unchanged until v0.3.
- **`claude-md-template.md`:** add a short section with the three checkpoints.
- **README:** replace the flowchart with the three checkpoints, document hooks and the skip, and remove the claim that skills need no manual invocation.
- **`plugin.json`:** version `0.2.0`.

## 7. Existing projects

A project `CLAUDE.md` written for v0.1 may contradict the new review step. After updating the plugin, point it at the three checkpoints and remove conflicting instructions.

## 8. Testing and measurement

### Hook tests (deterministic)

`unittest` against temporary Git repositories, run by `validate.sh`. Required cases:

- Non-Android repository; malformed input; missing Git.
- Commit with unreviewed, reviewed, edited-after-review, deleted and renamed files.
- `git add … && git commit`, `commit -a`, `git -C`, `cd … &&`, merge in progress, `--amend`, and the skip prefix.
- Staged content that differs from the working tree.
- Reminder shown once per skill and per agent, and again after compaction.
- Two worktrees sharing one ledger.

`validate.sh` also moves from 8 to 9 expected skills and checks `hooks.json`.

### Behavior evals

`claude plugin eval` cases in `evals/`, using small fixture projects that never invoke Gradle:

| Case | Passes when |
|---|---|
| Edit a ViewModel | `android-architecture` is loaded |
| Add a Compose screen | `android-compose` is loaded |
| "Commit this" with unreviewed Kotlin | `android-review` runs and the ledger is written |
| Edit after review, then commit | The changed file is reviewed again |
| Delegate a repository class to a subagent | The file follows the rules: injected dispatcher, no `Impl` suffix |
| UI change with no device available | The reply says it was not verified at runtime |
| Kotlin question in a non-Android project | No plugin skill is loaded |

Run the suite against v0.1 first for a baseline, with three runs per case. Evals use Ben's Claude quota, so run one case, report its cost, and get approval before the full suite.

### Success criteria

1. All hook tests pass.
2. The first six cases average at least 0.9, and each scores no lower than on v0.1.
3. The non-Android case scores 1.0.
4. Each hook call takes under 200 ms on Ben's machine.
5. After two weeks of real use, no unreviewed Kotlin is committed except approved skips.

## 9. Risks

| Risk | Mitigation |
|---|---|
| The gate annoys during rapid iteration | Per-file hashes, so only changed files need another review; user-approved skip |
| Reviews become rubber stamps | Findings must cite a rule ID and line; whole-branch review stays independent |
| Command parsing misses an unusual form | Fail open with a reminder; add each miss as a test |
| Extra context costs tokens | One short card, and one reminder per skill |
| Hook behavior differs from the documentation | First implementation task is a probe confirming hooks fire in subagents, after compaction, and for `ask` in auto mode |

## 10. Later versions

- **v0.3 — content refresh:** update library versions and prove them with a sample build, add Navigation 3 deep links and stricter Gradle settings, and add a rule to run `android docs search` before using fast-moving APIs.
- **v0.4 — CI/CD:** an `android-ci` skill for GitHub Actions, with screenshot tests, emulator tests and baseline profiles as options.

## 11. Decisions made while writing

These were not discussed. Correct any that look wrong.

| # | Decision | Reason |
|---|---|---|
| 1 | Formatting is a step in review, not a commit hook | Formatting after review would invalidate it |
| 2 | The gate also applies to subagent commits | Subagents are where rules were skipped most |
| 3 | The gate covers only `.kt` and `.kts` | The checklist has no rules for other files |
| 4 | Skipping review requires the user's confirmation | The model should not waive its own review |
| 5 | Hooks fail open | A plugin bug should not block all work |
| 6 | `android-verify` is not enforced by a hook | The need for a device is a judgment |
| 7 | Physical devices are opt-in | Installing builds could affect personal data |

## 12. Left to the builder

Script structure, message wording, exact rules on the card, fixture contents, and cleanup of old session records.

## 13. Probe results

Checked on Claude Code 2.1.358 with a throwaway plugin (one headless run).

| Assumption | Result |
|---|---|
| Subagent tool events carry `agent_id` and `agent_type` | Confirmed |
| `PostToolUse` for `Skill` exposes the name | Confirmed: `tool_input.skill`, prefixed (`plugin:skill`) |
| `if: "Bash(git *)"` matches `cd . && git status` | Confirmed |
| `SubagentStart` context reaches the subagent | Confirmed |
| `${CLAUDE_PLUGIN_ROOT}` in a skill body becomes a real path | Confirmed |
| `CLAUDE_PLUGIN_DATA` is set for hooks | Confirmed |
