"""Git helpers shared by the review ledger and the hooks."""
from __future__ import annotations

import os
import subprocess
import unicodedata
from pathlib import Path

KOTLIN_SUFFIXES = (".kt", ".kts")
SYMLINK_MODE = "120000"
GRADLE_PATTERNS = ("*.gradle", "*.gradle.kts", "*.versions.toml")


def git(cwd: Path, *args: str, stdin: str | None = None) -> str | None:
    """Run git and return stdout, or None on any failure."""
    try:
        result = subprocess.run(
            ["git", *args], cwd=cwd, input=stdin, capture_output=True, check=True,
            encoding="utf-8", errors="surrogateescape", timeout=8,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"},  # never contend for index.lock
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout


def repo_root(cwd: Path) -> Path | None:
    out = git(cwd, "rev-parse", "--show-toplevel")
    return Path(out.rstrip("\n")) if out else None


def common_dir(root: Path) -> Path:
    """The .git directory shared by every worktree of this repository."""
    out = git(root, "rev-parse", "--git-common-dir")
    if not out:
        raise RuntimeError(f"not a git repository: {root}")
    return (root / out.rstrip("\n")).resolve()


def is_android_project(root: Path) -> bool:
    if not any((root / name).is_file() for name in ("settings.gradle", "settings.gradle.kts")):
        return False
    # Exits 1, hence None, when nothing matches.
    return bool(git(root, "grep", "--untracked", "-lF", "com.android", "--", *GRADLE_PATTERNS))


def worktree_hashes(root: Path, paths: list[str]) -> dict[str, str | None]:
    """Repo-relative paths -> blob hash of the working-tree content (None if missing)."""
    present = [p for p in paths if (root / p).is_file()]
    hashes: dict[str, str | None] = {p: None for p in paths}
    if present:
        out = git(root, "hash-object", "--stdin-paths", stdin="".join(f"{p}\n" for p in present))
        digests = (out or "").split()
        if len(digests) != len(present):
            raise RuntimeError("git hash-object failed")
        hashes.update(zip(present, digests))
    return hashes


def under(root: Path, files: dict[str, str | None], paths) -> dict[str, str | None]:
    """The files at or below any of the absolute paths."""
    base = os.path.realpath(root)

    def relative(path: str) -> str:
        parent, name = os.path.split(path)
        return unicodedata.normalize("NFC", os.path.relpath(os.path.join(os.path.realpath(parent), name), base))

    wanted = {relative(path) for path in paths}

    def matches(file: str) -> bool:
        name = unicodedata.normalize("NFC", file)
        return "." in wanted or any(name == w or name.startswith(f"{w}/") for w in wanted)

    return {file: digest for file, digest in files.items() if matches(file)}


def changed_kotlin(root: Path, untracked: bool = True) -> dict[str, str | None]:
    """Uncommitted Kotlin files -> blob hash of the working-tree content (None if deleted)."""
    out = git(root, "status", "--porcelain", "-z", "-uall" if untracked else "-uno", "--no-renames")
    if out is None:
        raise RuntimeError("git status failed")
    paths = [entry[3:] for entry in out.split("\0") if entry]
    # A symlink has no code of its own; its target is checked under its own path.
    return worktree_hashes(
        root, [p for p in paths if p.endswith(KOTLIN_SUFFIXES) and not (root / p).is_symlink()])


def _kotlin_from_raw(out: str | None) -> dict[str, str | None]:
    """Parse `--raw -z` output: path -> new blob hash (None if deleted)."""
    if out is None:
        raise RuntimeError("git diff failed")
    fields = out.split("\0")
    files: dict[str, str | None] = {}
    for meta, path in zip(fields[::2], fields[1::2]):
        _, new_mode, _, new_hash, status = meta.split(" ")
        if path.endswith(KOTLIN_SUFFIXES) and new_mode != SYMLINK_MODE:
            files[path] = None if status == "D" else new_hash
    return files


def staged_kotlin(root: Path) -> dict[str, str | None]:
    """Staged Kotlin files -> blob hash of the staged content (None if deleted)."""
    return _kotlin_from_raw(git(root, "diff", "--cached", "--raw", "-z", "--no-renames", "--no-abbrev"))


def committed_kotlin(root: Path, commit: str) -> dict[str, str | None]:
    """Kotlin files changed by a commit -> blob hash of the committed content (None if deleted)."""
    return _kotlin_from_raw(git(root, "diff-tree", "--root", "--no-commit-id", "-r", "--raw", "-z",
                                "--no-renames", "--no-abbrev", commit))
