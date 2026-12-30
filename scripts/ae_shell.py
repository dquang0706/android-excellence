"""Find `git commit` calls in a shell command and what each one would commit.

Best effort: covers the forms an agent normally writes. When a path cannot be
known (a glob, a variable), the scope widens; when the repository cannot be
known, the directory is None. The commit check after the command is the backstop.
"""
from __future__ import annotations

import os
import re
import shlex
from dataclasses import dataclass, field, replace
from pathlib import Path

from ae_git import repo_root

HEREDOC = re.compile(r"(?<!<)<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n.*?^[ \t]*\2[ \t]*$", re.M | re.S)
TOPLEVEL_CALL = re.compile(r"\$\(\s*git rev-parse --show-toplevel\s*\)")
TOPLEVEL = "__AE_TOPLEVEL__"
ASSIGNMENT = re.compile(r"^\w+=")
SUBSTITUTION = re.compile(r"(?:\w+=)?\$\((.*)\)", re.S)
COMMIT_TEXT = re.compile(r"\bgit\b.*\bcommit\b", re.S)
FORMAT_TASK = re.compile(r"(spotless\w*Apply|ktlint\w*Format|ktfmtFormat\w*|format(Kotlin\w*)?)$")
PUNCTUATION = "();<>|&\n"
UNKNOWN_PATH = re.compile(r"[*?\[{$`]|^:")

SHELL_PREFIXES = {
    "if", "elif", "while", "until", "then", "do", "else", "{", "!",
    "time", "command", "env", "nohup", "exec",
}
GRADLE_VALUE_OPTIONS = {
    "--tests", "-p", "--project-dir", "-b", "--build-file", "-c", "--settings-file", "-I",
    "--init-script", "-g", "--gradle-user-home", "-x", "--exclude-task", "--max-workers", "--console",
}
GIT_VALUE_OPTIONS = {"-c", "--namespace", "--exec-path", "--config-env"}
COMMIT_VALUE_OPTIONS = {
    "--message", "--file", "--reuse-message", "--reedit-message", "--template",
    "--author", "--date", "--cleanup", "--fixup", "--squash", "--trailer",
}


@dataclass(frozen=True)
class Scope:
    """What gets committed beyond the files staged before the command ran."""

    everything: bool = False  # any changed file, including untracked ones
    tracked: bool = False  # any changed tracked file
    paths: tuple[str, ...] = ()  # changed files at or below these absolute paths
    only: bool = False  # ignore the index: `git commit -- <paths>`
    unstaged: tuple[str, ...] = ()  # taken out of the index by the same command
    unstaged_all: bool = False


@dataclass
class CommitCall:
    directory: Path | None  # None: could not be determined
    skip: bool = False  # AE_SKIP_REVIEW=1 prefixes this commit
    formats: bool = False  # a formatter runs earlier in the command
    scope: Scope = field(default_factory=Scope)


def _strip_comments(text: str) -> str:
    kept: list[str] = []
    quote = ""
    index = 0
    while index < len(text):
        char = text[index]
        if char == "\\" and quote != "'":
            kept.append(text[index:index + 2])
            index += 2
            continue
        if quote:
            quote = "" if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char == "#" and (index == 0 or text[index - 1] in " \t\n;&|("):
            end = text.find("\n", index)
            index = len(text) if end < 0 else end
            continue
        kept.append(char)
        index += 1
    return "".join(kept)


def _tokens(command: str) -> list[str]:
    text = HEREDOC.sub(r"\3\n", command.replace("\\\n", " "))
    text = _strip_comments(TOPLEVEL_CALL.sub(TOPLEVEL, text))
    lexer = shlex.shlex(text, posix=True, punctuation_chars=PUNCTUATION)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer)


def _is_punctuation(token: str) -> bool:
    return bool(token) and all(char in PUNCTUATION for char in token)


def _resolve(base: Path | None, target: str) -> Path | None:
    if target.startswith(TOPLEVEL):
        root = repo_root(base) if base else None
        return root / target[len(TOPLEVEL):].lstrip("/") if root else None
    if "$" in target or "`" in target or target in ("", "-"):
        return None
    path = Path(target).expanduser()
    if path.is_absolute():
        return path
    return base / path if base else None


def _without_timeout(args: list[str]) -> list[str]:
    while args and args[0].startswith("-"):
        args = args[2:] if args[0] in ("-k", "-s", "--kill-after", "--signal") else args[1:]
    return args[1:]  # the duration


def _runs_formatter(program: str, args: list[str]) -> bool:
    if program in ("ktlint", "ktfmt"):
        return program == "ktfmt" or bool({"-F", "--format"} & set(args))
    if program not in ("gradle", "gradlew"):
        return False
    value_follows = False
    for arg in args:
        if value_follows:
            value_follows = False
        elif arg.startswith("-"):
            value_follows = arg in GRADLE_VALUE_OPTIONS
        elif FORMAT_TASK.match(arg.rsplit(":", 1)[-1]):
            return True
    return False


class _Parser:
    def __init__(self, cwd: Path):
        self.directory: Path | None = cwd
        self.outer: list[Path | None] = []
        self.scope = Scope()
        self.formats = False
        self.calls: list[CommitCall] = []

    def paths(self, directory: Path | None, args: list[str]) -> tuple[str, ...] | None:
        """Absolute paths for the arguments, or None if any of them is not literal."""
        resolved = [None if UNKNOWN_PATH.search(arg) else _resolve(directory, arg) for arg in args]
        if None in resolved:
            return None
        return tuple(os.path.normpath(path) for path in resolved)

    def nested(self, text: str) -> None:
        directory, outer = self.directory, self.outer
        try:
            self.run(_tokens(text))
        except ValueError:
            pass
        self.directory, self.outer = directory, outer

    def segment(self, words: list[str]) -> None:
        skip = False
        for word in words:
            inner = SUBSTITUTION.fullmatch(word)
            if inner:
                self.nested(inner.group(1))
        while words:
            if words[0] in SHELL_PREFIXES or ASSIGNMENT.match(words[0]):
                skip = skip or words[0] == "AE_SKIP_REVIEW=1"
                words = words[1:]
            elif words[0] == "timeout":
                words = _without_timeout(words[1:])
            else:
                break
        if not words:
            return
        program, args = words[0].rsplit("/", 1)[-1], words[1:]
        if program in ("cd", "pushd"):
            targets = [arg for arg in args if arg != "--"]
            self.directory = _resolve(self.directory, targets[0]) if targets else None
        elif program in ("bash", "sh", "zsh"):
            flag = next((i for i, arg in enumerate(args) if re.fullmatch(r"-\w*c", arg)), None)
            if flag is not None and flag + 1 < len(args):
                self.nested(args[flag + 1])
        elif program in ("xargs", "find"):
            if "git" in args and "add" in args:
                self.scope = replace(self.scope, everything=True)
        elif program == "git":
            self.git(args, skip)
        elif _runs_formatter(program, args):
            self.formats = True

    def git(self, args: list[str], skip: bool) -> None:
        directory = self.directory
        while args and args[0].startswith("-"):
            option, args = args[0], args[1:]
            if option == "-C" and args:
                directory, args = _resolve(directory, args[0]), args[1:]
            elif option.startswith(("--git-dir", "--work-tree")):
                directory = None
                args = args if "=" in option else args[1:]
            elif option in GIT_VALUE_OPTIONS:
                args = args[1:]
        if not args:
            return
        command, args = args[0], args[1:]
        if command in ("add", "stage"):
            self.add(directory, args)
        elif command in ("restore", "reset"):
            self.unstage(directory, command, args)
        elif command == "commit":
            scope = self.commit_scope(directory, args)
            self.calls.append(CommitCall(directory, skip, self.formats, scope))

    def add(self, directory: Path | None, args: list[str]) -> None:
        options = {arg for arg in args if arg.startswith("-")}
        names = [arg for arg in args if not arg.startswith("-")]
        paths = self.paths(directory, names)
        if paths is None or any(o.startswith("--pathspec-from-file") for o in options):
            self.scope = replace(self.scope, everything=True)
        elif paths:
            self.scope = replace(self.scope, paths=self.scope.paths + paths)
        elif options & {"-u", "--update", "-p", "--patch", "-i", "--interactive", "-e", "--edit"}:
            self.scope = replace(self.scope, tracked=True)
        elif options & {"-A", "--all", "--no-ignore-removal"}:
            self.scope = replace(self.scope, everything=True)

    def unstage(self, directory: Path | None, command: str, args: list[str]) -> None:
        options = {arg for arg in args if arg.startswith("-")}
        names = [arg for arg in args if not arg.startswith("-")]
        if command == "restore" and not options & {"--staged", "-S"}:
            return
        if command == "reset":
            if options & {"--soft", "--hard", "--keep", "--merge"}:
                return
            names = [name for name in names if not name.startswith("HEAD")]
            if not names:
                self.scope = replace(self.scope, unstaged_all=True)
                return
        paths = self.paths(directory, names)
        if paths:
            self.scope = replace(self.scope, unstaged=self.scope.unstaged + paths)

    def commit_scope(self, directory: Path | None, args: list[str]) -> Scope:
        scope, names, include = self.scope, [], False
        index = 0
        while index < len(args):
            arg = args[index]
            index += 1
            if arg == "--":
                names += args[index:]
                break
            if arg.startswith("--"):
                if arg.startswith("--pathspec-from-file"):
                    scope = replace(scope, everything=True)
                elif arg in ("--all", "--patch", "--interactive"):
                    scope = replace(scope, tracked=True)
                include |= arg == "--include"
                index += arg in COMMIT_VALUE_OPTIONS
            elif arg.startswith("-") and len(arg) > 1:
                for position, flag in enumerate(arg[1:], start=2):
                    if flag in "ap":
                        scope = replace(scope, tracked=True)
                    elif flag == "i":
                        include = True
                    elif flag in "mFCct":
                        index += position == len(arg)  # the value is the next argument
                        break
                    elif flag in "Su":
                        break
            else:
                names.append(arg)
        if not names:
            return scope
        paths = self.paths(directory, names)
        if paths is None:
            return replace(scope, everything=True)
        return replace(scope, paths=scope.paths + paths) if include else Scope(paths=paths, only=True)

    def run(self, tokens: list[str]) -> list[CommitCall]:
        words: list[str] = []
        drop_next = False
        for token in [*tokens, "\n"]:
            if _is_punctuation(token):
                if "<" in token or ">" in token:
                    if words and words[-1].isdigit():
                        words.pop()  # the file descriptor in `2>`
                    drop_next = True
                    continue
                drop_next = False
                self.segment(words)
                words = []
                for char in token:
                    if char == "(":
                        self.outer = [*self.outer, self.directory]
                    elif char == ")" and self.outer:
                        self.directory = self.outer[-1]
                        self.outer = self.outer[:-1]
            elif drop_next:
                drop_next = False
            else:
                words.append(token)
        return self.calls


def mentions_commit(command: str) -> bool:
    return bool(COMMIT_TEXT.search(command))


def parse_commits(command: str, cwd: Path) -> list[CommitCall]:
    try:
        tokens = _tokens(command)
    except ValueError:  # unbalanced quotes
        if not mentions_commit(command):
            return []
        moves = re.search(r"\b(cd|pushd)\b|\s-C\b|--git-dir|--work-tree", command)
        return [CommitCall(None)] if moves else [CommitCall(cwd, scope=Scope(everything=True))]
    return _Parser(cwd).run(tokens)
