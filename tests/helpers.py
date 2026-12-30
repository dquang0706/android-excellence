import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
}


class RepoTestCase(unittest.TestCase):
    """A temporary Android-shaped repository with one commit."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.root = self.new_repo("repo")
        self.commit_all(date="2020-01-01T00:00:00Z")

    def new_repo(self, name, android=True):
        root = self.tmp / name
        root.mkdir()
        self.git("init", "-q", "-b", "main", cwd=root)
        self.write("settings.gradle.kts", 'rootProject.name = "x"\n', root)
        plugin = "com.android.application" if android else "org.jetbrains.kotlin.jvm"
        self.write("app/build.gradle.kts", f'plugins {{ id("{plugin}") }}\n', root)
        return root

    def git(self, *args, cwd=None, **env):
        return subprocess.run(["git", *args], cwd=cwd or self.root, check=True, text=True,
                              capture_output=True, env={**os.environ, **GIT_ENV, **env}).stdout

    def write(self, path, text, root=None):
        target = (root or self.root) / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def commit_all(self, root=None, date=None):
        self.git("add", "-A", cwd=root)
        self.git("commit", "-q", "-m", "c", cwd=root, **({"GIT_COMMITTER_DATE": date} if date else {}))
