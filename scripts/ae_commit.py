"""Decide whether a commit may run, and check what it contained afterwards."""
from __future__ import annotations

import os
import time
from pathlib import Path

from ae_git import (
    KOTLIN_SUFFIXES, changed_kotlin, committed_kotlin, git, is_android_project, repo_root,
    staged_kotlin, under,
)
from ae_shell import CommitCall, Scope, mentions_commit, parse_commits
from review_ledger import unreviewed

MAX_LISTED = 10
SEVERITY = ("allow", "remind", "ask", "deny")
IN_PROGRESS = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")

DENY_UNREVIEWED = """\
Commit blocked: {n} Kotlin file(s) have not been reviewed in their current form:
{paths}
Load android-excellence:android-review, review these files, then commit again.
If the change affects runtime behavior, run android-excellence:android-verify first."""
DENY_FORMAT = (
    "Commit blocked: this command formats code and commits it in one step, so the committed code "
    "would differ from the reviewed code. Run the formatter first, review, then commit."
)
ASK_SKIP = "Commit {n} Kotlin file(s) without an Android review?"
ASK_SKIP_FORMAT = "Format the code and commit the result without an Android review?"
REMIND = (
    "Could not tell which repository this commit targets. If it contains Kotlin changes, "
    "make sure android-review has covered them."
)
COMMITTED_UNREVIEWED = """\
The commit just made contains {n} Kotlin file(s) that were not reviewed in their committed form:
{paths}
Load android-excellence:android-review, review these files now, and fix any finding in a follow-up commit.
Next time, change files, review them, and commit in separate commands."""


def _listed(paths: list[str]) -> str:
    lines = paths[:MAX_LISTED]
    if len(paths) > MAX_LISTED:
        lines.append(f"…and {len(paths) - MAX_LISTED} more")
    return "\n".join(lines)


def _involved(root: Path, scope: Scope) -> dict[str, str | None]:
    files: dict[str, str | None] = {}
    if not scope.only and not scope.unstaged_all:
        files = staged_kotlin(root)
        for path in under(root, files, scope.unstaged):
            del files[path]
    if scope.everything:
        files.update(changed_kotlin(root))
    elif scope.tracked or scope.paths:
        if scope.tracked:
            files.update(changed_kotlin(root, untracked=False))
        if scope.paths:
            files.update(under(root, changed_kotlin(root), scope.paths))
    return files


def _may_include_kotlin(scope: Scope) -> bool:
    return scope.everything or scope.tracked or any(
        path.endswith(KOTLIN_SUFFIXES) or os.path.isdir(path) for path in scope.paths
    )


def _in_progress(root: Path) -> bool:
    """A merge, cherry-pick, revert or rebase is being resolved."""
    git_dir = (git(root, "rev-parse", "--absolute-git-dir") or "").rstrip("\n")
    return any(os.path.exists(os.path.join(git_dir, name)) for name in IN_PROGRESS)


def _decide_one(call: CommitCall) -> tuple[str, str]:
    if call.directory is None:
        return "remind", REMIND
    root = repo_root(call.directory)
    if root is None:
        return "allow", ""
    pending = unreviewed(root, _involved(root, call.scope))
    reformats = call.formats and _may_include_kotlin(call.scope)
    # Cheapest checks first: most commits stop here.
    if not pending and not reformats:
        return "allow", ""
    if not is_android_project(root) or _in_progress(root):
        return "allow", ""
    if call.skip:
        return "ask", ASK_SKIP_FORMAT if reformats else ASK_SKIP.format(n=len(pending))
    if reformats:
        return "deny", DENY_FORMAT
    return "deny", DENY_UNREVIEWED.format(n=len(pending), paths=_listed(pending))


def decide(calls: list[CommitCall]) -> tuple[str, str]:
    """The strictest verdict across all commits in the command."""
    verdicts = [("allow", ""), *map(_decide_one, calls)]
    return max(verdicts, key=lambda verdict: SEVERITY.index(verdict[0]))


def unreviewed_commits(command: str, cwd: Path, seconds: float) -> list[tuple[str, list[str]]]:
    """(commit, unreviewed Kotlin paths) for commits made in the last `seconds`."""
    if not mentions_commit(command):
        return []
    calls = parse_commits(command, cwd)
    if any(call.skip for call in calls):
        return []
    found = []
    # The hook's cwd may already reflect a `cd` in the command, so check it as well.
    roots = {repo_root(directory) for directory in [cwd, *(c.directory for c in calls)] if directory}
    for root in roots - {None}:
        since = int(time.time() - seconds)
        out = git(root, "rev-list", "--no-merges", "--max-count=10", f"--max-age={since}", "HEAD")
        commits = [(sha, unreviewed(root, committed_kotlin(root, sha))) for sha in (out or "").split()]
        commits = [(sha, paths) for sha, paths in commits if paths]
        if commits and is_android_project(root) and not _in_progress(root):
            found += commits
    return found


def committed_message(paths: list[str]) -> str:
    return COMMITTED_UNREVIEWED.format(n=len(paths), paths=_listed(paths))
