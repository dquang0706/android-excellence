"""Remembers which skills each agent context has loaded or been reminded about.

One JSON list per context: <data_dir>/state/<session>/<agent or "main">.json
"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path


def _file(data_dir: Path, session: str, agent: str | None) -> Path:
    return data_dir / "state" / session / f"{agent or 'main'}.json"


def _load(path: Path) -> list[str]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def is_known(data_dir: Path, session: str, agent: str | None, skill: str) -> bool:
    return skill in _load(_file(data_dir, session, agent))


def remember(data_dir: Path, session: str, agent: str | None, skill: str) -> None:
    path = _file(data_dir, session, agent)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted({*_load(path), skill})), encoding="utf-8")


def reset_main(data_dir: Path, session: str) -> None:
    _file(data_dir, session, None).unlink(missing_ok=True)


def prune(data_dir: Path, max_age_days: int = 14) -> None:
    state = data_dir / "state"
    if not state.is_dir():
        return
    cutoff = time.time() - max_age_days * 86400
    for session in state.iterdir():
        if session.stat().st_mtime < cutoff:
            shutil.rmtree(session, ignore_errors=True)
