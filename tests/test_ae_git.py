import unittest
from unittest import mock

from helpers import RepoTestCase

import ae_git


class AeGitTest(RepoTestCase):
    def test_android_project_detected(self):
        self.assertTrue(ae_git.is_android_project(self.root))

    def test_android_detected_from_untracked_version_catalog(self):
        root = self.new_repo("catalog", android=False)
        self.write("gradle/libs.versions.toml", 'agp = { id = "com.android.library" }\n', root)
        self.assertTrue(ae_git.is_android_project(root))

    def test_plain_kotlin_project_not_android(self):
        self.assertFalse(ae_git.is_android_project(self.new_repo("jvm", android=False)))

    def test_no_settings_file_not_android(self):
        (self.root / "settings.gradle.kts").unlink()
        self.assertFalse(ae_git.is_android_project(self.root))

    def test_changed_includes_untracked_and_modified_and_deleted(self):
        self.write("a/Keep.kt", "class Keep")
        self.write("a/Gone.kt", "class Gone")
        self.commit_all()
        self.write("a/Keep.kt", "class Keep2")
        (self.root / "a/Gone.kt").unlink()
        self.write("a/New.kt", "class New")
        self.write("README.md", "hi")
        changed = ae_git.changed_kotlin(self.root)
        self.assertEqual(set(changed), {"a/Keep.kt", "a/Gone.kt", "a/New.kt"})
        self.assertIsNone(changed["a/Gone.kt"])
        self.assertEqual(changed["a/New.kt"], self.git("hash-object", "a/New.kt").strip())

    def test_staged_hash_differs_from_worktree_when_edited_after_add(self):
        self.write("A.kt", "class A")
        self.git("add", "A.kt")
        staged_hash = self.git("hash-object", "A.kt").strip()
        self.write("A.kt", "class A2")
        self.assertEqual(ae_git.staged_kotlin(self.root), {"A.kt": staged_hash})
        self.assertNotEqual(ae_git.changed_kotlin(self.root)["A.kt"], staged_hash)

    def test_staged_deletion_is_none(self):
        self.write("A.kt", "class A")
        self.commit_all()
        self.git("rm", "-q", "A.kt")
        self.assertEqual(ae_git.staged_kotlin(self.root), {"A.kt": None})

    def test_git_missing_returns_none(self):
        with mock.patch.dict("os.environ", {"PATH": ""}):
            self.assertIsNone(ae_git.git(self.root, "status"))

    def test_outside_repository_has_no_root(self):
        self.assertIsNone(ae_git.repo_root(self.tmp))


if __name__ == "__main__":
    unittest.main()
