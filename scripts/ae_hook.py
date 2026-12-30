#!/usr/bin/env python3
"""Claude Code hook entry point: ae_hook.py <event>, hook JSON on stdin.

Fails open: any error is written to stderr and the action continues.
"""
from __future__ import annotations

import json
import os
import sys
from collections.abc import Mapping
from pathlib import Path

CARD = Path(__file__).resolve().parent.parent / "hooks" / "core-rules.md"
READ_ONLY_AGENTS = {"Explore", "Plan", "android-excellence:android-reviewer"}


REMINDER = (
    "This file is covered by android-excellence:{skill}, which is not loaded yet. "
    "Load it now and check this edit against it before continuing."
)
ARCHITECTURE_NAMES = ("ViewModel", "Repository", "UseCase", "DataSource", "Dao")


def _android_root(directory: Path) -> Path | None:
    from ae_git import is_android_project, repo_root

    root = repo_root(directory)
    return root if root is not None and is_android_project(root) else None


def _data_dir(env: Mapping[str, str]) -> Path | None:
    value = env.get("CLAUDE_PLUGIN_DATA")
    return Path(value) if value else None


def skill_for(path: str, content: str) -> str | None:
    """The most specific skill for a repo-relative path. First match wins."""
    file = Path(path)
    if file.name.endswith(".gradle.kts"):
        return "android-modularization"
    if file.suffix != ".kt":
        return None
    if {"test", "androidTest"} & set(file.parts[:-1]):
        return "android-testing"
    if "@Composable" in content:
        return "android-compose"
    if file.stem.endswith(ARCHITECTURE_NAMES):
        return "android-architecture"
    return "kotlin-conventions"


def _card(event_name: str, payload: dict) -> dict | None:
    if _android_root(Path(payload["cwd"])) is None:
        return None
    return {"hookEventName": event_name, "additionalContext": CARD.read_text(encoding="utf-8")}


def _session_start(payload: dict, env: Mapping[str, str]) -> dict | None:
    data_dir = _data_dir(env)
    if data_dir:
        from ae_state import prune, reset_main

        prune(data_dir)
        if payload.get("source") in ("compact", "clear"):
            reset_main(data_dir, payload["session_id"])  # the skill text may be gone
    return _card("SessionStart", payload)


def _subagent_start(payload: dict, env: Mapping[str, str]) -> dict | None:
    if payload.get("agent_type") in READ_ONLY_AGENTS:
        return None
    return _card("SubagentStart", payload)


def _skill_loaded(payload: dict, env: Mapping[str, str]) -> dict | None:
    data_dir = _data_dir(env)
    if data_dir:
        from ae_state import remember

        skill = payload["tool_input"]["skill"].removeprefix("android-excellence:")
        remember(data_dir, payload["session_id"], payload.get("agent_id"), skill)
    return None


def _kotlin_edit(payload: dict, env: Mapping[str, str]) -> dict | None:
    tool_input = payload["tool_input"]
    file = Path(payload["cwd"], tool_input["file_path"]).resolve()
    data_dir = _data_dir(env)
    if data_dir is None or file.suffix not in (".kt", ".kts"):
        return None
    directory = next(parent for parent in file.parents if parent.is_dir())
    root = _android_root(directory)
    if root is None:
        return None
    content = tool_input.get("new_string") or tool_input.get("content") or ""
    if file.is_file():
        content += file.read_text(encoding="utf-8", errors="replace")
    skill = skill_for(str(file.relative_to(root.resolve())), content)
    if skill is None:
        return None

    from ae_state import is_known, remember

    context = (data_dir, payload["session_id"], payload.get("agent_id"), skill)
    if is_known(*context):
        return None
    remember(*context)
    return {"hookEventName": "PreToolUse", "additionalContext": REMINDER.format(skill=skill)}


def _commit_gate(payload: dict, env: Mapping[str, str]) -> dict | None:
    from ae_commit import decide, parse_commits

    command = payload["tool_input"]["command"]
    verdict, message = decide(parse_commits(command, Path(payload["cwd"])))
    if verdict == "allow":
        return None  # emitting "allow" would bypass the user's own permission prompt
    output = {"hookEventName": "PreToolUse"}
    if verdict == "remind":
        output["additionalContext"] = message
    else:
        output["permissionDecision"] = verdict
        output["permissionDecisionReason"] = message
    return output


def _commit_check(payload: dict, env: Mapping[str, str]) -> dict | None:
    """Backstop for what the gate cannot see, such as files written by the same command."""
    data_dir = _data_dir(env)
    if data_dir is None:
        return None
    from ae_commit import committed_message, unreviewed_commits
    from ae_state import is_known, remember

    seconds = payload.get("duration_ms", 60_000) / 1000 + 3
    commits = unreviewed_commits(payload["tool_input"]["command"], Path(payload["cwd"]), seconds)
    paths: set[str] = set()
    for sha, files in commits:
        context = (data_dir, payload["session_id"], payload.get("agent_id"), f"commit:{sha}")
        if not is_known(*context):
            remember(*context)
            paths.update(files)
    if not paths:
        return None
    return {"hookEventName": "PostToolUse", "additionalContext": committed_message(sorted(paths))}


EVENTS = {
    "session-start": _session_start,
    "subagent-start": _subagent_start,
    "skill-loaded": _skill_loaded,
    "kotlin-edit": _kotlin_edit,
    "commit-gate": _commit_gate,
    "commit-check": _commit_check,
}


def handle(event: str, payload: dict, env: Mapping[str, str]) -> dict | None:
    output = EVENTS[event](payload, env)
    return {"hookSpecificOutput": output} if output else None


def main() -> int:
    try:
        result = handle(sys.argv[1], json.load(sys.stdin), os.environ)
        if result:
            print(json.dumps(result))
    except Exception as error:  # fail open: a plugin bug must not block work
        print(f"android-excellence hook skipped: {error!r}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
