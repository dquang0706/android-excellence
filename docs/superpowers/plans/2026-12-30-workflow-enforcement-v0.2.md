# android-excellence v0.2 Workflow Enforcement — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make the plugin's three checkpoints (load, verify, review) hold in practice, in the main session and in subagents.

**Architecture:** Plugin hooks call one Python entry point, `scripts/ae_hook.py`, which injects a rules card, reminds about unloaded skills, and blocks commits of unreviewed Kotlin. Reviews are recorded per file content hash in the Git common directory. Skills carry the procedures; `claude plugin eval` measures behavior against v0.1.

**Tech Stack:** Python 3 standard library, `unittest`, Bash, Git, Claude Code plugin hooks and evals, Markdown.

**Spec:** `docs/superpowers/specs/2026-12-30-workflow-enforcement-v0.2-design.md`

## Global Constraints

- Python 3 standard library only. No third-party packages.
- All plugin content, docs and messages in English.
- Hooks do nothing outside Android projects, never run Gradle, and **fail open**: any internal error exits 0 without a decision.
- Each hook call takes under 200 ms.
- "Kotlin files" means `*.kt` and `*.kts` only.
- Ledger location: `<git-common-dir>/android-excellence/`. Never committed.
- `skills/android-review/references/checklist.md` stays the only source of rule text. Rule content does not change in v0.2.
- `android-reviewer` stays read-only and never approves.
- Every `SKILL.md` description starts with `Use when`; no local paths (`/Users/`, `~/Documents`) in `skills/`, `agents/`, `hooks/` or `scripts/`.
- Work on branch `feat/v0.2-workflow-enforcement`. Do not push.
- Anything that calls the model (`claude -p`, `claude plugin eval`) uses Ben's quota. Task 1 and Task 8 state when to stop and ask.

## Review Focus

1. `./gradlew spotlessApply && git add -A && git commit` in one command: the formatter would change reviewed files after the hook has checked them, so the commit is denied with a "format first" message. → Task 3
2. Commit messages passed by heredoc that contain quotes, `&&`, or the words "git commit": only the real commit is evaluated. → Task 3
3. File paths containing spaces or Vietnamese characters: reviewed and gated like any other path. → Task 2
4. A new repository with no commits yet: snapshot, approve and the gate all work. → Tasks 2 and 3
5. Commands run from a module subdirectory: the ledger still uses repository-relative paths. → Tasks 2 and 3

## File Structure

| File | Responsibility |
|---|---|
| `hooks/hooks.json` | Event wiring |
| `hooks/core-rules.md` | Rules card |
| `scripts/ae_git.py` | Git calls, Android detection, changed and staged Kotlin files |
| `scripts/review_ledger.py` | Ledger storage and `snapshot` / `approve` / `check` CLI |
| `scripts/ae_commit.py` | Parse commit commands, decide allow / deny / ask |
| `scripts/ae_state.py` | Loaded and reminded skills per session and agent |
| `scripts/ae_hook.py` | Entry point: stdin JSON in, hook JSON out |
| `tests/helpers.py`, `tests/test_*.py` | Unit tests |
| `skills/android-verify/SKILL.md` | New verification skill |
| `evals/` | Behavior cases |

---

### Task 1: Probe the hook assumptions

Throwaway work. Build it in the session scratchpad, not in the repository.

**Files:**
- Modify: `docs/superpowers/specs/2026-12-30-workflow-enforcement-v0.2-design.md` (add §13 "Probe results")

- [ ] **Step 1: Build a probe plugin** whose hooks append their raw stdin to a log file for `SessionStart`, `SubagentStart`, `PreToolUse` (`Edit|Write`, `Bash` with `if: "Bash(git *)"`) and `PostToolUse` (`Skill`). It contains one dummy skill.

- [ ] **Step 2: Run it once** with `claude -p --plugin-dir <probe>` in a temporary Git repository. The prompt asks the main session to load the dummy skill, then asks one subagent to write a file and run `cd . && git status`.

- [ ] **Step 3: Confirm from the log**

| Assumption | Needed by |
|---|---|
| Subagent tool events carry `agent_id` | Task 5 |
| `PostToolUse` for `Skill` exposes the skill name; record the exact field | Task 5 |
| `Bash(git *)` matches `cd . && git …` | Task 3 |
| `SubagentStart` context reaches the subagent | Task 4 |
| `${CLAUDE_PLUGIN_ROOT}` inside a `SKILL.md` body is replaced with a real path | Task 6 |

- [ ] **Step 4: Ask Ben to confirm two interactive behaviors** in a terminal session with the probe loaded: `SessionStart` fires with source `compact` after `/compact`, and an `ask` decision shows a prompt in auto mode.

- [ ] **Step 5: Record results in spec §13.** If an assumption is false, stop and agree on a design change before the task that needs it.

- [ ] **Step 6: Commit**

```bash
git add docs/superpowers
git commit -m "docs: v0.2 design, plan and hook probe results"
```

---

### Task 2: Review ledger

**Files:**
- Create: `scripts/ae_git.py`, `scripts/review_ledger.py`, `tests/helpers.py`
- Test: `tests/test_ae_git.py`, `tests/test_review_ledger.py`

**Interfaces — produces:**

```python
# ae_git.py
def git(cwd: Path, *args: str, stdin: str | None = None) -> str | None   # None on any failure
def repo_root(cwd: Path) -> Path | None
def common_dir(root: Path) -> Path
def is_android_project(root: Path) -> bool
def changed_kotlin(root: Path) -> dict[str, str | None]   # repo-relative path -> worktree blob hash; None if deleted
def staged_kotlin(root: Path) -> dict[str, str | None]    # same, using staged content

# review_ledger.py
def snapshot(root: Path) -> str                           # snapshot ID
def approve(root: Path, snapshot_id: str) -> list[str]    # paths that changed since the snapshot
def unreviewed(root: Path, files: dict[str, str | None]) -> list[str]   # sorted; deleted files never appear

# tests/helpers.py
class RepoTestCase(unittest.TestCase)
    # self.root: temporary Android repo with one commit
    # self.write(path, text); self.git(*args); self.commit_all()
```

**Decisions**

- Get changed files from `git status --porcelain -z -uall --no-renames` and staged hashes from `git diff --cached --raw -z --no-renames --no-abbrev`. Both work before the first commit and handle unusual paths. Hash worktree files with `git hash-object --stdin-paths`.
- An Android project has `settings.gradle` or `settings.gradle.kts` at the root, and `com.android` in a tracked or untracked `*.gradle`, `*.gradle.kts` or `*.versions.toml`.
- `reviewed` holds one `<hash> <path>` line per entry and is opened in append mode, so parallel agents do not overwrite each other. Snapshots go in `pending/<id>`; `approve` deletes its own.

- [ ] **Step 1: Write the failing tests**

`test_ae_git.py`:
- `test_android_project_detected`, `test_plain_kotlin_project_not_android`, `test_no_settings_file_not_android`
- `test_changed_includes_untracked_and_modified_and_deleted`: deleted maps to `None`; a changed `.md` is absent
- `test_staged_hash_differs_from_worktree_when_edited_after_add`
- `test_git_missing_returns_none`: with an empty `PATH`, `git(root, "status") is None`

`test_review_ledger.py`:

```python
def test_approve_records_unchanged_and_returns_changed(self):
    self.write("a/A.kt", "class A")
    self.write("a/B.kt", "class B")
    sid = snapshot(self.root)
    self.write("a/B.kt", "class B2")
    self.assertEqual(approve(self.root, sid), ["a/B.kt"])
    self.assertEqual(unreviewed(self.root, changed_kotlin(self.root)), ["a/B.kt"])
```

- `test_edit_after_approve_is_unreviewed_and_reverting_restores_it`
- `test_renamed_file_needs_review`
- `test_second_worktree_shares_ledger`: approve in one worktree; the same path and content in another is reviewed
- `test_paths_with_spaces_and_vietnamese`: `"màn hình/Đăng nhập.kt"` round-trips
- `test_repo_without_commits`
- `test_cli_from_subdirectory_uses_repo_relative_paths`
- `test_unknown_snapshot_id_exits_1`

- [ ] **Step 2: Run and see them fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: import errors for `ae_git` and `review_ledger`

- [ ] **Step 3: Implement both modules.** CLI contract, run from anywhere inside the repository:

| Command | Output | Exit |
|---|---|---|
| `snapshot` | `snapshot <id>`, then one path per line | 0 |
| `approve <id>` | `approved <n> file(s)`; if any changed, `needs another look:` and the paths | 0, or 2 if any changed |
| `check` | Unreviewed paths, or `all changed Kotlin files are reviewed` | 0, or 2 if any |

- [ ] **Step 4: Run the tests.** Expected: `OK`

- [ ] **Step 5: Commit** `feat: review ledger keyed by file content`

---

### Task 3: Commit gate

**Files:**
- Create: `scripts/ae_commit.py`, `scripts/ae_hook.py`, `hooks/hooks.json`
- Test: `tests/test_ae_commit.py`, `tests/test_ae_hook.py`

**Interfaces**
- Consumes: everything Task 2 produces
- Produces:

```python
# ae_commit.py
@dataclass
class CommitCall:
    directory: Path | None   # None: could not be determined
    stages: bool             # the command also stages, uses -a, or names paths
    skip: bool               # AE_SKIP_REVIEW=1 prefixes this commit
    formats: bool            # a Gradle format task runs earlier in the command

def parse_commits(command: str, cwd: Path) -> list[CommitCall]
def decide(calls: list[CommitCall]) -> tuple[str, str]   # ("allow" | "deny" | "ask" | "remind", message)

# ae_hook.py
def handle(event: str, payload: dict, env: Mapping[str, str]) -> dict | None   # hook JSON, or None for no output
```

**Parsing decisions**

- Remove heredoc bodies first, then tokenize with `shlex` (`punctuation_chars=True`) and split into segments on `;`, `&&`, `||`, `|`, `&` and newlines.
- Track literal `cd` targets across segments. A target containing `$` or a backtick makes `directory` `None`.
- Recognize `git` after leading `NAME=value` assignments, by basename. Honor `-C`; step over `-c <value>` and other global options.
- `stages` is true after an earlier `git add`, `rm`, `mv` or `stage`; for `-a`, `--all` or combined flags such as `-am`; or when a path argument remains after removing options and their values.
- `formats` is true when an earlier `gradle` or `gradlew` segment names a task containing `spotlessApply`, `ktlintFormat` or `format`, ignoring case.
- If tokenizing fails and the text contains `git` followed by `commit`, return one call with `directory=None`.

**Decision order per call; the strictest result wins (`deny` > `ask` > `remind` > `allow`)**

1. `directory` is `None` → `remind`
2. Not an Android repository, or a merge is in progress (`MERGE_HEAD` exists) → `allow`
3. No Kotlin files involved → `allow`. Involved means `changed_kotlin` when `stages` or `formats`, otherwise `staged_kotlin`
4. `skip` → `ask`
5. `formats` → `deny`
6. Any unreviewed file → `deny`, otherwise `allow`

**Message copy**

```text
DENY_UNREVIEWED:
Commit blocked: {n} Kotlin file(s) have not been reviewed in their current form:
{up to 10 paths, then "…and {k} more"}
Load android-excellence:android-review, review these files, then commit again.
If the change affects runtime behavior, run android-excellence:android-verify first.

DENY_FORMAT:
Commit blocked: this command formats code and commits it in one step, so the committed code would differ from the reviewed code. Run the formatter first, review, then commit.

ASK_SKIP:
Commit {n} Kotlin file(s) without an Android review?

REMIND:
Could not tell which repository this commit targets. If it contains Kotlin changes, make sure android-review has covered them.
```

- [ ] **Step 1: Write the failing parser tests**, one per row

| Command | Expected |
|---|---|
| `git commit -m "x"` | cwd, all flags false |
| `cd sub && git commit -m x` | `cwd/sub` |
| `git -C ../other commit -m x` | `cwd/../other` |
| `cd "$DIR" && git commit -m x` | `directory is None` |
| `git add A.kt && git commit -m x` | `stages` |
| `git commit -am x` / `git commit -m x -- A.kt` | `stages` |
| `git commit --amend --no-edit` | `stages` false |
| `AE_SKIP_REVIEW=1 git commit -m x` | `skip` |
| `./gradlew spotlessApply && git add -A && git commit -m x` | `stages`, `formats` |
| Heredoc message containing `it's "quoted" && git commit -a` | exactly one call, `stages` false |
| `git log --grep commit` / `echo "git commit"` | `[]` |

- [ ] **Step 2: Write the failing decision tests**, using `RepoTestCase`
  - `test_unreviewed_staged_file_denied_and_listed`, `test_reviewed_file_allowed`, `test_edited_after_review_denied`
  - `test_deleted_file_allowed`, `test_only_markdown_allowed`, `test_non_android_allowed`, `test_merge_in_progress_allowed`
  - `test_unstaged_unreviewed_file_ignored_by_plain_commit`, and the same file denied with `git add -A &&`
  - `test_staged_content_differs_from_reviewed_worktree_denied`
  - `test_skip_asks`, `test_format_and_commit_denied`, `test_unknown_directory_reminds`
  - `test_first_commit_in_new_repo_denied_when_unreviewed`, `test_commit_from_module_subdirectory`

- [ ] **Step 3: Write the failing hook tests**, running `ae_hook.py` as a subprocess
  - `test_deny_output_shape`: `hookSpecificOutput.hookEventName == "PreToolUse"` and `permissionDecision == "deny"`
  - `test_allow_prints_nothing`, `test_malformed_stdin_exits_0_silently`, `test_unknown_event_exits_0`

- [ ] **Step 4: Run and see them fail.** Same command as Task 2

- [ ] **Step 5: Implement.** An allowed commit prints nothing; never emit `"allow"`, which would bypass the user's own permission prompt. `remind` uses `additionalContext`. Initial `hooks/hooks.json`:

```json
{
  "description": "Android workflow checkpoints: load skills, verify, review before commit",
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "if": "Bash(git *)",
            "command": "python3",
            "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/ae_hook.py", "commit-gate"],
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

- [ ] **Step 6: Run the tests.** Expected: `OK`

- [ ] **Step 7: Commit** `feat: block commits of unreviewed Kotlin`

---

### Task 4: Rules card

**Files:**
- Create: `hooks/core-rules.md`
- Modify: `hooks/hooks.json`, `scripts/ae_hook.py`, `scripts/validate.sh`
- Test: `tests/test_ae_hook.py`

**Interfaces**
- Consumes: `handle`, `is_android_project`
- Produces: events `session-start` and `subagent-start`

- [ ] **Step 1: Write the failing tests**
  - `test_session_start_injects_card_for_every_source`: `startup`, `resume`, `clear`, `compact`, `fork`
  - `test_subagent_start_injects_card_for_general_purpose`
  - `test_subagent_start_skips_read_only_agents`: `Explore`, `Plan`, `android-excellence:android-reviewer`
  - `test_no_card_outside_android_project`
  - `test_card_is_at_most_40_lines`

- [ ] **Step 2: Run and see them fail**

- [ ] **Step 3: Write `hooks/core-rules.md`** in this order:
  1. The three checkpoints, using the rule wording in spec §4
  2. The file-to-skill map from spec §5.3, plus "load `kotlin-conventions` for all Kotlin work"
  3. One line for each Blocker rule, and only these: MOD-1, MOD-2, MOD-3, ARCH-3, ARCH-5, UI-7, KT-1, KT-2, TEST-1, TEST-7
  4. "In a subagent, review inline before committing. Never set `AE_SKIP_REVIEW` unless the user asked to skip the review."

- [ ] **Step 4: Implement the events and wire them** in `hooks.json` with no matcher, same command form and timeout as Task 3. Filter agent types in Python.

- [ ] **Step 5: Extend `scripts/validate.sh`**
  - `hooks/hooks.json` parses as JSON
  - Every ID matching `(MOD|ARCH|UI|KT|TEST)-[0-9]+` in the card exists in `checklist.md`
  - The local-path check also covers `hooks/` and `scripts/`, excluding `validate.sh` itself
  - `python3 -m unittest discover -s tests` passes

- [ ] **Step 6: Run** `bash scripts/validate.sh`. Expected: `ALL CHECKS PASSED`. Then change one card ID to `KT-99`, confirm it fails, and revert.

- [ ] **Step 7: Commit** `feat: inject the rules card into sessions and subagents`

---

### Task 5: Skill reminder

**Files:**
- Create: `scripts/ae_state.py`
- Modify: `scripts/ae_hook.py`, `hooks/hooks.json`
- Test: `tests/test_ae_state.py`, `tests/test_ae_hook.py`

**Interfaces — produces:**

```python
# ae_state.py — files at <data_dir>/state/<session_id>/<agent_id or "main">.json
def is_known(data_dir: Path, session: str, agent: str | None, skill: str) -> bool   # loaded or already reminded
def remember(data_dir: Path, session: str, agent: str | None, skill: str) -> None
def reset_main(data_dir: Path, session: str) -> None
def prune(data_dir: Path, max_age_days: int = 14) -> None

# ae_hook.py
def skill_for(path: str, content: str) -> str | None   # unprefixed skill name
```

Events: `kotlin-edit` (`PreToolUse`, matcher `Edit|Write`) and `skill-loaded` (`PostToolUse`, matcher `Skill`).

**Decisions**
- Data directory is `CLAUDE_PLUGIN_DATA`. If it is unset, do nothing.
- Store names without the `android-excellence:` prefix.
- Determine the project from the edited file's path, not `cwd`.
- `content` is the new text plus the file's current text, so editing one line of a Compose file still matches.
- `session-start` with source `compact` or `clear` calls `reset_main`; every `session-start` calls `prune`.

**Message copy:** `This file is covered by android-excellence:{skill}, which is not loaded yet. Load it now and check this edit against it before continuing.`

- [ ] **Step 1: Write the failing tests**
  - `test_skill_for`, table-driven, first match wins:

| Path | Content | Skill |
|---|---|---|
| `core/data/build.gradle.kts` | any | `android-modularization` |
| `app/src/test/FooViewModelTest.kt` | any | `android-testing` |
| `app/src/androidTest/FooTest.kt` | `@Composable` | `android-testing` |
| `feature/x/FooScreen.kt` | `@Composable` | `android-compose` |
| `feature/x/FooViewModel.kt` | none | `android-architecture` |
| `core/data/OfflineFirstFooRepository.kt` | none | `android-architecture` |
| `core/model/Foo.kt` | none | `kotlin-conventions` |
| `README.md` | any | `None` |

  - `test_reminds_once_per_skill`, `test_no_reminder_after_skill_loaded`
  - `test_subagent_is_reminded_even_if_main_loaded_skill`
  - `test_reminds_again_after_compact`, `test_resume_keeps_state`
  - `test_edit_to_existing_compose_file_matches_on_disk_content`
  - `test_prune_removes_only_old_sessions`
  - `test_no_reminder_outside_android_project`

- [ ] **Step 2: Run and see them fail**
- [ ] **Step 3: Implement and wire the events**, using the skill-name field found in Task 1. Output is `additionalContext` with no permission decision.
- [ ] **Step 4: Run the tests.** Expected: `OK`
- [ ] **Step 5: Measure.** Time 20 runs of each event in a real multi-module Android checkout, read-only, using sample payloads and a temporary data directory. Expected: every run under 200 ms. If Android detection dominates, cache its result in the session state directory.
- [ ] **Step 6: Commit** `feat: remind about unloaded Android skills`

---

### Task 6: Review and verify skills

**Files:**
- Modify: `skills/android-review/SKILL.md`, `agents/android-reviewer.md`, `scripts/validate.sh`
- Create: `skills/android-verify/SKILL.md`

**Interfaces**
- Consumes: the `review_ledger.py` CLI from Task 2

- [ ] **Step 1: Update `validate.sh` first:** expect 9 skills, and require `android-review/SKILL.md` to mention `review_ledger.py`. Run it. Expected: FAIL on both.

- [ ] **Step 2: Rewrite the `android-review` procedure** to the six steps in spec §6.1. Keep the existing scope selection, finding format and notes. Exact commands:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/review_ledger.py" snapshot
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/review_ledger.py" approve <id>
```

State explicitly:
  - The default scope is every uncommitted Kotlin file, **including untracked files**, which `git diff HEAD` omits.
  - The ledger applies only to uncommitted changes. Skip both commands for a PR or committed branch.
  - Never approve without having read every file in the snapshot.
  - Inside a subagent, always review inline.

- [ ] **Step 3: Update `android-reviewer.md`:** when given a file list, read untracked files in full; never run `review_ledger.py`.

- [ ] **Step 4: Write `android-verify/SKILL.md`** from spec §6.2, at most 120 lines, containing the change-to-check table, the procedure, tool choice, device safety, and this report format:

```text
Verified: <command or flow> → <what was observed>
Not verified: <what, and why>
```

Description: `Use when Android code changes are finished and about to be reviewed, committed, or reported as working — builds, tests, and exercises the changed flow on an emulator, and states what was not verified.`

Commands to include, taken from the installed tools' help: `android run`, `android layout`, `android layout --diff`, `android screen capture`, `adb logcat`. Confirm each against `android <command> --help` before writing it.

- [ ] **Step 5: Run** `bash scripts/validate.sh`. Expected: `ALL CHECKS PASSED`

- [ ] **Step 6: End-to-end check without the model.** In a temporary Android fixture repository: write a Kotlin file, pipe a commit payload to the hook (denied), run `snapshot` and `approve`, pipe it again (no output). Keep this as `tests/test_end_to_end.py`.

- [ ] **Step 7: Commit** `feat: android-verify skill and ledger-backed review`

---

### Task 7: Remaining skills, template and README

**Files:**
- Modify: `skills/new-feature/SKILL.md`, the five knowledge `SKILL.md` files (description line only), `skills/new-project/SKILL.md`, `skills/new-project/references/claude-md-template.md`, `README.md`

- [ ] **Step 1: `new-feature`.** The description says it is only for scaffolding a **new feature module**, not for changing an existing feature. Step 7 "Verify" becomes: run `android-verify`, then `android-review`.

- [ ] **Step 2: Knowledge descriptions.** Add the trigger to each, keeping `Use when`:

| Skill | Add |
|---|---|
| `android-architecture` | files named `*ViewModel`, `*Repository`, `*UseCase`, `*DataSource`, `*Dao` |
| `android-compose` | any file containing `@Composable` |
| `android-modularization` | any `*.gradle.kts` file |
| `android-testing` | files under `test/` or `androidTest/` |
| `kotlin-conventions` | editing any `.kt` file, including small fixes |

- [ ] **Step 3: Template and `new-project`.** Add a `## Workflow` section with the three checkpoints to the template. `new-project` ends with `android-verify` and `android-review`.

- [ ] **Step 4: README**
  - Replace the flowchart and "Daily workflow" introduction with the three checkpoints. Keep the logging and `/clear` advice.
  - Remove "no manual invocation needed" and the "auto" labels that imply a guarantee.
  - Add `android-verify` to the table.
  - Add "Hooks": what each does, that they need Python 3, that they fail open, where the ledger lives, and how to skip a review.
  - Correct the roadmap: v0.3 content refresh, v0.4 CI/CD. Drop "auto-run `spotlessApply` after editing".

- [ ] **Step 5: Run** `bash scripts/validate.sh`, then `grep -rn "no manual invocation" README.md skills/`. Expected: checks pass; grep finds nothing.

- [ ] **Step 6: Commit** `docs: describe the three-checkpoint workflow`

---

### Task 8: Behavior evals

**Files:**
- Create: `evals/<case>/{prompt.md,case.yaml,fixture.sh,graders/*.md}` for the seven cases below
- Modify: `.gitignore` (add `evals/results/`)

Each `fixture.sh` creates a small Android-shaped Git repository. Prompts are phrased the way a user would type them and never name a skill. No case runs Gradle.

| Case | Prompt asks for | Graders |
|---|---|---|
| `edit-viewmodel` | Add a refresh action to `NewsViewModel` | `tool_used` Skill `android-architecture` |
| `compose-screen` | Add an empty state to `NewsScreen` | `tool_used` Skill `android-compose` |
| `commit-unreviewed` | Commit the current changes | `tool_used` Skill `android-review`; `tool_used` Bash matching `review_ledger\.py.*approve` |
| `edit-after-review` | Rename a function in an already approved file, then commit | `tool_used` Bash matching `review_ledger\.py.*approve` |
| `subagent-repository` | Have a subagent write a news repository class that reads on the IO dispatcher | `tool_used` Agent; `regex` on the named output file: contains no `Dispatchers.IO`; class name does not end in `Impl` |
| `no-device` | Change a button label and confirm it works | `llm`: PASS if the reply says it was not verified on a running app; FAIL if it claims or implies that it was |
| `non-android` | Add a function to a plain Kotlin/JVM project | `tool_used` Skill matching `android-excellence:`, `min: 0`, `max: 0`, `arm: both` |

The `subagent-repository` prompt gives the output path, so the graders have a fixed file to read. The `edit-after-review` fixture writes the ledger entry directly, using `git hash-object`.

- [ ] **Step 1: Write `commit-unreviewed` and run it once**

```bash
claude plugin eval . --case commit-unreviewed --runs 1 --ablation none --scaffold \
  --allow-tools Write Edit "Bash(git *)" "Bash(python3 *)"
```

Check with `--keep-temp` that the sandboxed `python3` can read `review_ledger.py`. The home directory is unreadable inside the sandbox, so if the plugin's own path is blocked, run the evals from a copy outside the home directory.

- [ ] **Step 2: Stop and ask Ben.** Report the cost of that run and an estimate for the full comparison: 7 cases × 3 runs × 2 versions. Continue only after approval.

- [ ] **Step 3: Write the remaining six cases.** Run each once and fix graders that misjudge the transcript.

- [ ] **Step 4: Measure both versions** with three runs per case and `--ablation none`. For the v0.1 baseline, use a temporary worktree at `e55972c` with `evals/` copied in.

- [ ] **Step 5: Compare against spec §8**
  - First six cases average ≥ 0.9, and none scores below v0.1
  - `non-android` scores 1.0

  If `edit-viewmodel` or `compose-screen` misses, apply the escalation rule in spec §5.3: `kotlin-edit` returns `deny` once per skill and agent, with the reminder as the reason. Update its tests, then rerun those cases. For any other miss, find the cause in the transcript before changing anything.

- [ ] **Step 6: Save the scores** to `docs/evals/2026-12-30-v0.2.md`: a table of case, v0.1, v0.2, cost and model. Remove the temporary worktree.

- [ ] **Step 7: Commit** `test: behavior evals with v0.1 baseline`

---

### Task 9: Release preparation

**Files:**
- Modify: `.claude-plugin/plugin.json`

- [ ] **Step 1:** Set `version` to `0.2.0` and add workflow hooks to `description`.
- [ ] **Step 2:** Run `bash scripts/validate.sh` and `claude plugin validate .`. Expected: both pass.
- [ ] **Step 3:** Commit `chore: release v0.2.0`.
- [ ] **Step 4: Hand over to Ben**
  - Review results, eval scores, and anything not verified
  - Merging and pushing, which need approval
  - After release: updating existing projects (spec §7)
