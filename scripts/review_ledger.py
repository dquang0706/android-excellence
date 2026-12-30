#!/usr/bin/env python3
"""Records which Kotlin file contents have been reviewed.

Entries are "<blob hash> <path>", kept in the Git common directory so every
worktree shares them. Usage: review_ledger.py snapshot [path...] | approve <id> | check
"""
from __future__ import annotations

import os
import secrets
import sys
import time
from pathlib import Path

from ae_git import changed_kotlin, common_dir, repo_root, under, worktree_hashes


def _store(root: Path) -> Path:
    return common_dir(root) / "android-excellence"


def _read(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8", errors="surrogateescape").split("\n")
    return {name: digest for digest, name in (line.split(" ", 1) for line in lines if line)}


def _reviewed(root: Path) -> set[str]:
    path = _store(root) / "reviewed"
    if not path.is_file():
        return set()
    return set(path.read_text(encoding="utf-8", errors="surrogateescape").split("\n"))


def _prune(pending: Path, max_age_days: int = 7) -> None:
    """Drop snapshots whose review was abandoned."""
    cutoff = time.time() - max_age_days * 86400
    for path in pending.iterdir() if pending.is_dir() else ():
        if path.stat().st_mtime < cutoff:
            path.unlink(missing_ok=True)


def _write(path: Path, entries: dict[str, str], mode: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open(mode, encoding="utf-8", errors="surrogateescape", newline="\n") as handle:
        handle.write("".join(f"{digest} {name}\n" for name, digest in entries.items()))


def unreviewed(root: Path, files: dict[str, str | None]) -> list[str]:
    present = {p: h for p, h in files.items() if h is not None}
    if not present:
        return []
    reviewed = _reviewed(root)
    return sorted(p for p, h in present.items() if f"{h} {p}" not in reviewed)


def snapshot(root: Path, paths: list[str] | None = None) -> str:
    """Remember the changed Kotlin files, optionally only those under the absolute paths."""
    snapshot_id = secrets.token_hex(4)
    files = under(root, changed_kotlin(root), paths) if paths else changed_kotlin(root)
    present = {p: h for p, h in files.items() if h is not None}
    _prune(_store(root) / "pending")
    _write(_store(root) / "pending" / snapshot_id, present, "w")
    return snapshot_id


def approve(root: Path, snapshot_id: str) -> list[str]:
    """Record files unchanged since the snapshot; return the snapshot's other files."""
    return _approve(root, snapshot_id)[1]


def _approve(root: Path, snapshot_id: str) -> tuple[int, list[str]]:
    pending = _store(root) / "pending" / snapshot_id
    if not snapshot_id.isalnum() or not pending.is_file():
        raise KeyError(snapshot_id)
    seen = _read(pending)
    now = worktree_hashes(root, list(seen))
    matching = {p: h for p, h in seen.items() if now[p] == h}
    if matching:
        _write(_store(root) / "reviewed", matching, "a")
    pending.unlink()
    return len(matching), unreviewed(root, now)


def main(argv: list[str]) -> int:
    root = repo_root(Path.cwd())
    if root is None:
        print("not inside a git repository", file=sys.stderr)
        return 1
    if argv[:1] == ["snapshot"]:
        snapshot_id = snapshot(root, [os.path.abspath(path) for path in argv[1:]])
        print(f"snapshot {snapshot_id}")
        print("".join(f"{p}\n" for p in sorted(_read(_store(root) / "pending" / snapshot_id))), end="")
        return 0
    if len(argv) == 2 and argv[0] == "approve":
        try:
            count, changed = _approve(root, argv[1])
        except KeyError:
            print(f"unknown snapshot: {argv[1]}", file=sys.stderr)
            return 1
        print(f"approved {count} file(s)")
        if changed:
            print("needs another look:", *changed, sep="\n")
        return 2 if changed else 0
    if argv == ["check"]:
        files = unreviewed(root, changed_kotlin(root))
        print("\n".join(files) or "all changed Kotlin files are reviewed")
        return 2 if files else 0
    print(__doc__, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
