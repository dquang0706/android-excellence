import os
import subprocess
import sys
import time
import unittest

from helpers import SCRIPTS, RepoTestCase

from ae_git import changed_kotlin, staged_kotlin
from review_ledger import approve, snapshot, unreviewed


class ReviewLedgerTest(RepoTestCase):
    def pending(self, root=None):
        root = root or self.root
        return unreviewed(root, changed_kotlin(root))

    def cli(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(SCRIPTS / "review_ledger.py"), *args],
                              cwd=cwd or self.root, text=True, capture_output=True)

    def test_approve_records_unchanged_and_returns_changed(self):
        self.write("a/A.kt", "class A")
        self.write("a/B.kt", "class B")
        sid = snapshot(self.root)
        self.write("a/B.kt", "class B2")
        self.assertEqual(approve(self.root, sid), ["a/B.kt"])
        self.assertEqual(self.pending(), ["a/B.kt"])

    def test_file_created_after_snapshot_is_not_ours_but_stays_unreviewed(self):
        self.write("A.kt", "class A")
        sid = snapshot(self.root)
        self.write("Late.kt", "class Late")
        self.assertEqual(approve(self.root, sid), [])
        self.assertEqual(self.pending(), ["Late.kt"])

    def test_cli_snapshot_limited_to_paths(self):
        for path in ("a/A.kt", "a/B.kt", "c/C.kt"):
            self.write(path, "class X")
        self.assertEqual(self.cli("snapshot", "A.kt", cwd=self.root / "a").stdout.splitlines()[1:], ["a/A.kt"])
        self.assertEqual(self.cli("snapshot", "a").stdout.splitlines()[1:], ["a/A.kt", "a/B.kt"])

    def test_edit_after_approve_is_unreviewed_and_reverting_restores_it(self):
        self.write("A.kt", "class A")
        approve(self.root, snapshot(self.root))
        self.assertEqual(self.pending(), [])
        self.write("A.kt", "class A2")
        self.assertEqual(self.pending(), ["A.kt"])
        self.write("A.kt", "class A")
        self.assertEqual(self.pending(), [])

    def test_renamed_file_needs_review(self):
        self.write("A.kt", "class A")
        approve(self.root, snapshot(self.root))
        (self.root / "A.kt").rename(self.root / "B.kt")
        self.assertEqual(self.pending(), ["B.kt"])

    def test_deleted_file_never_unreviewed(self):
        self.write("A.kt", "class A")
        self.commit_all()
        (self.root / "A.kt").unlink()
        self.assertEqual(self.pending(), [])

    def test_second_worktree_shares_ledger(self):
        other = self.tmp / "wt"
        self.git("worktree", "add", "-q", str(other))
        self.write("A.kt", "class A")
        approve(self.root, snapshot(self.root))
        self.write("A.kt", "class A", other)
        self.assertEqual(self.pending(other), [])

    def test_paths_with_spaces_and_vietnamese(self):
        path = "màn hình/Đăng nhập.kt"
        self.write(path, "class A")
        self.assertEqual(self.pending(), [path])
        self.assertEqual(approve(self.root, snapshot(self.root)), [])
        self.assertEqual(self.pending(), [])

    def test_repo_without_commits(self):
        root = self.new_repo("fresh")
        self.write("A.kt", "class A", root)
        self.assertIn("A.kt", self.pending(root))
        self.assertEqual(approve(root, snapshot(root)), [])
        self.assertEqual(self.pending(root), [])

    def test_cli_from_subdirectory_uses_repo_relative_paths(self):
        self.write("a/A.kt", "class A")
        result = self.cli("snapshot", cwd=self.root / "a")
        lines = result.stdout.splitlines()
        self.assertEqual((result.returncode, lines[1:]), (0, ["a/A.kt"]))
        sid = lines[0].removeprefix("snapshot ")
        self.assertEqual(self.cli("check").returncode, 2)
        done = self.cli("approve", sid, cwd=self.root / "a")
        self.assertEqual((done.returncode, done.stdout), (0, "approved 1 file(s)\n"))
        check = self.cli("check")
        self.assertEqual((check.returncode, check.stdout),
                         (0, "all changed Kotlin files are reviewed\n"))

    def test_cli_approve_reports_changed_files(self):
        self.write("A.kt", "class A")
        sid = self.cli("snapshot").stdout.splitlines()[0].removeprefix("snapshot ")
        self.write("A.kt", "class A2")
        result = self.cli("approve", sid)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "approved 0 file(s)\nneeds another look:\nA.kt\n")

    def test_symlinks_are_ignored(self):
        self.write("A.kt", "class A")
        (self.root / "Link.kt").symlink_to("A.kt")
        self.assertEqual(self.pending(), ["A.kt"])
        self.git("add", "-A")
        self.assertEqual(set(staged_kotlin(self.root)), {"A.kt"})

    def test_snapshot_removes_abandoned_ones(self):
        self.write("A.kt", "class A")
        old, recent = snapshot(self.root), snapshot(self.root)
        folder = self.root / ".git/android-excellence/pending"
        past = time.time() - 8 * 86400
        os.utime(folder / old, (past, past))
        new = snapshot(self.root)
        self.assertEqual({p.name for p in folder.iterdir()}, {recent, new})

    def test_unknown_snapshot_id_exits_1(self):
        for bad in ("nope", "../reviewed"):
            self.assertEqual(self.cli("approve", bad).returncode, 1)


if __name__ == "__main__":
    unittest.main()
