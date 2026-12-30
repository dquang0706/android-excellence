#!/usr/bin/env python3
"""Write the new-project templates to a directory, to prove that they build.

Usage: render_skeleton.py <output dir> [--package=com.example.news] [network] [database] [spotless]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent.parent / "skills/new-project/references/gradle-skeleton.md"
OPTIONS = {"network", "database", "spotless"}
VALUES = {"PACKAGE_PATH": "com/example/news", "PACKAGE": "com.example.news", "APP_NAME": "News", "MIN_SDK": "24"}
FILE = re.compile(r"^### `([^`]+)`\n(.*?)^```\w+\n(.*?)^```$", re.M | re.S)
ONLY = re.compile(r"\*\*Only with ([\w ]+)\.\*\*")


def wanted(condition: str, options: set[str]) -> bool:
    return bool(options & set(condition.split(" or ")))


def select(text: str, options: set[str]) -> str:
    kept, keep = [], True
    for line in text.splitlines():
        marker = re.match(r"\s*(?://|#) >>> (.+)$", line)
        if marker:
            keep = wanted(marker[1], options)
        elif re.match(r"\s*(?://|#) <<<$", line):
            keep = True
        elif keep:
            kept.append(line)
    return "\n".join(kept) + "\n"


def fill(text: str) -> str:
    for name, value in VALUES.items():
        text = text.replace("{{%s}}" % name, value)
    return text


def render(output: Path, options: set[str]) -> list[Path]:
    written = []
    for path, intro, body in FILE.findall(TEMPLATE.read_text(encoding="utf-8")):
        only = ONLY.search(intro)
        if only and not wanted(only[1], options):
            continue
        target = output / fill(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(fill(select(body, options)), encoding="utf-8")
        written.append(target)
    return written


if __name__ == "__main__":
    arguments = sys.argv[1:]
    for argument in [a for a in arguments if a.startswith("--package=")]:
        arguments.remove(argument)
        VALUES["PACKAGE"] = argument.split("=", 1)[1]
        VALUES["PACKAGE_PATH"] = VALUES["PACKAGE"].replace(".", "/")
    if not arguments or not set(arguments[1:]) <= OPTIONS:
        sys.exit(__doc__)
    for file in render(Path(arguments[0]), set(arguments[1:])):
        print(file)
