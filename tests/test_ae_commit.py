import subprocess
import unittest
from pathlib import Path

from helpers import RepoTestCase

from ae_commit import CommitCall, Scope, decide, parse_commits
from review_ledger import approve, snapshot

CWD = Path("/work/repo")


def call(directory=CWD, skip=False, formats=False, **scope):
    paths = tuple(str(p) for p in scope.pop("paths", ()))
    return CommitCall(directory, skip, formats, Scope(paths=paths, **scope))


ALL = {"everything": True}
TRACKED = {"tracked": True}


class ParseCommitsTest(unittest.TestCase):
    CASES = [
        ('git commit -m "x"', [call()]),
        ("cd sub && git commit -m x", [call(CWD / "sub")]),
        ("cd /other && git status; git commit -m x", [call(Path("/other"))]),
        ("pushd /other && git commit -m x", [call(Path("/other"))]),
        ("git -C ../other commit -m x", [call(CWD / "../other")]),
        ("git -c user.name=x --no-pager commit -m x", [call()]),
        ('cd "$DIR" && git commit -m x', [call(None)]),
        ("cd `pwd` && git commit -m x", [call(None)]),
        # what the command stages
        ("git add A.kt && git commit -m x", [call(paths=[CWD / "A.kt"])]),
        ("git add A.kt\ngit commit -m x", [call(paths=[CWD / "A.kt"])]),
        ("git add -- 'a b.kt' c.md && git commit -m x", [call(paths=[CWD / "a b.kt", CWD / "c.md"])]),
        ("git add . && git commit -m x", [call(paths=[CWD])]),
        ("cd sub && git add ../A.kt && git commit -m x", [call(CWD / "sub", paths=[CWD / "A.kt"])]),
        ("git add -A app && git commit -m x", [call(paths=[CWD / "app"])]),
        ("git add -A && git commit -m x", [call(**ALL)]),
        ("git add --all && git commit -m x", [call(**ALL)]),
        ("git add '*.kt' && git commit -m x", [call(**ALL)]),
        ('git add "$F" && git commit -m x', [call(**ALL)]),
        ("git add -u && git commit -m x", [call(**TRACKED)]),
        ("find . -name '*.kt' | xargs git add && git commit -m x", [call(**ALL)]),
        ("find . -name '*.kt' -exec git add {} + && git commit -m x", [call(**ALL)]),
        ("git rm -q A.kt && git commit -m x", [call()]),
        ("git commit -am x", [call(**TRACKED)]),
        ("git commit --all -m x", [call(**TRACKED)]),
        ("git commit -m x -- A.kt", [call(paths=[CWD / "A.kt"], only=True)]),
        ("git commit A.kt -m x", [call(paths=[CWD / "A.kt"], only=True)]),
        ("git commit -i A.kt -m x", [call(paths=[CWD / "A.kt"])]),
        ("git restore --staged B.kt && git commit -m x", [call(unstaged=(str(CWD / "B.kt"),))]),
        ("git reset -q HEAD B.kt && git commit -m x", [call(unstaged=(str(CWD / "B.kt"),))]),
        ("git reset --soft HEAD~1 && git commit -m x", [call()]),
        ("git commit --amend --no-edit", [call()]),
        ("git commit -F msg.txt --author 'a b <c>'", [call()]),
        ("git commit -qm all", [call()]),
        ("git commit -m x 2>&1 | tail -3", [call()]),
        ("git commit -m x > /dev/null", [call()]),
        ("AE_SKIP_REVIEW=1 git commit -m x", [call(skip=True)]),
        ("AE_SKIP_REVIEW=0 git commit -m x", [call()]),
        # formatters
        ("./gradlew spotlessApply && git add -A && git commit -m x", [call(formats=True, **ALL)]),
        ("./gradlew :app:spotlessKotlinApply; git commit -m x", [call(formats=True)]),
        ("./gradlew :app:ktlintFormat; git commit -m x", [call(formats=True)]),
        ("./gradlew ktlintMainSourceSetFormat; git commit -m x", [call(formats=True)]),
        ("ktlint -F && git commit -m x", [call(formats=True)]),
        ("./gradlew test && git commit -m x", [call()]),
        ("./gradlew :a:test --tests '*DateFormatterTest' && git commit -m x", [call()]),
        ("./gradlew :a:test --tests format && git commit -m x", [call()]),
        ("./gradlew :feature:information:test && git commit -m x", [call()]),
        ("./gradlew spotlessCheck && git commit -m x", [call()]),
        # shell shapes
        ("git commit -m a && git commit -m b", [call(), call()]),
        ("(cd sub && git commit -m x)", [call(CWD / "sub")]),
        ("(cd sub && ls); git commit -m x", [call()]),
        ("if git commit -m x; then echo ok; fi", [call()]),
        ("if git add -A; then git commit -m x; fi", [call(**ALL)]),
        ("until git commit -m x; do sleep 1; done", [call()]),
        ("timeout 60 git commit -m x", [call()]),
        ("timeout -k 5 60 git commit -m x", [call()]),
        ("nohup git commit -m x", [call()]),
        ('out="$(git commit -m x 2>&1)"', [call()]),
        ("out=$(git commit -m x)", [call()]),
        ("bash -c 'cd sub && git commit -m x' && git commit -m y", [call(CWD / "sub"), call()]),
        ("git add -A # don't forget\ngit commit -m x", [call(**ALL)]),
        ('git commit -m "fix: crash\n\n#123"', [call()]),
        ('git commit -m "a # b" && git commit -m c', [call(), call()]),
        ("git log --grep commit", []),
        ('echo "git commit"', []),
        ("git commit-tree abc", []),
        ("# git commit -m x", []),
    ]

    def test_table(self):
        for command, expected in self.CASES:
            with self.subTest(command):
                self.assertEqual(parse_commits(command, CWD), expected)

    def test_heredoc_message(self):
        command = (
            "git commit -m \"$(cat <<'EOF'\n"
            "fix: it's \"quoted\" && git commit -a\n\n"
            "Co-Authored-By: X <x@example.com>\n"
            "EOF\n)\""
        )
        self.assertEqual(parse_commits(command, CWD), [call()])

    def test_command_after_heredoc_is_still_seen(self):
        command = "cat > m.txt <<EOF\ndon't\nEOF\ngit commit -F m.txt"
        self.assertEqual(parse_commits(command, CWD), [call()])

    def test_unparseable_commit_checks_everything_in_cwd(self):
        self.assertEqual(parse_commits("git commit -m 'oops", CWD), [call(**ALL)])

    def test_unparseable_commit_elsewhere_has_unknown_directory(self):
        self.assertEqual(parse_commits("cd x && git commit -m 'oops", CWD), [call(None)])


class DecideTest(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.write("app/A.kt", "class A")

    def verdict(self, command="git commit -m x", cwd=None):
        return decide(parse_commits(command, cwd or self.root))

    def review(self):
        self.assertEqual(approve(self.root, snapshot(self.root)), [])

    def test_unreviewed_staged_file_denied_and_listed(self):
        self.git("add", "-A")
        verdict, message = self.verdict()
        self.assertEqual(verdict, "deny")
        self.assertIn("1 Kotlin file(s)", message)
        self.assertIn("app/A.kt", message)
        self.assertIn("android-excellence:android-review", message)

    def test_long_list_is_truncated(self):
        for i in range(12):
            self.write(f"b/F{i:02}.kt", "class F")
        self.git("add", "-A")
        self.assertIn("…and 3 more", self.verdict()[1])

    def test_reviewed_file_allowed(self):
        self.review()
        self.git("add", "-A")
        self.assertEqual(self.verdict()[0], "allow")

    def test_edited_after_review_denied(self):
        self.review()
        self.write("app/A.kt", "class A2")
        self.git("add", "-A")
        self.assertEqual(self.verdict()[0], "deny")

    def test_deleted_file_allowed(self):
        self.commit_all()
        self.git("rm", "-q", "app/A.kt")
        self.assertEqual(self.verdict()[0], "allow")

    def test_only_markdown_allowed(self):
        self.commit_all()
        self.write("README.md", "x")
        self.assertEqual(self.verdict("git add -A && git commit -m x")[0], "allow")

    def test_non_android_allowed(self):
        root = self.new_repo("jvm", android=False)
        self.git("add", "-A", cwd=root)
        self.assertEqual(self.verdict(cwd=root)[0], "allow")

    def test_outside_repository_allowed(self):
        self.assertEqual(self.verdict(cwd=self.tmp)[0], "allow")

    def test_merge_in_progress_allowed(self):
        self.write("M.kt", "class M0")
        self.commit_all()
        self.git("switch", "-qc", "side")
        self.write("M.kt", "class Side")
        self.commit_all()
        self.git("switch", "-q", "main")
        self.write("M.kt", "class Main")
        self.commit_all()
        with self.assertRaises(subprocess.CalledProcessError):
            self.git("merge", "side")
        self.write("M.kt", "class Merged")
        self.git("add", "-A")
        self.assertEqual(self.verdict()[0], "allow")

    def test_unstaged_unreviewed_file_ignored_by_plain_commit(self):
        self.write("README.md", "x")
        self.git("add", "README.md")
        self.assertEqual(self.verdict()[0], "allow")
        self.assertEqual(self.verdict("git add -A && git commit -m x")[0], "deny")

    def test_staged_content_differs_from_reviewed_worktree_denied(self):
        self.git("add", "-A")
        self.write("app/A.kt", "class A2")
        self.review()
        self.assertEqual(self.verdict()[0], "deny")

    def test_skip_asks(self):
        self.git("add", "-A")
        self.assertEqual(self.verdict("AE_SKIP_REVIEW=1 git commit -m x"),
                         ("ask", "Commit 1 Kotlin file(s) without an Android review?"))

    def test_skip_on_reviewed_files_does_not_ask(self):
        self.review()
        self.git("add", "-A")
        self.assertEqual(self.verdict("AE_SKIP_REVIEW=1 git commit -m x")[0], "allow")

    def test_format_and_commit_denied(self):
        self.review()
        verdict, message = self.verdict("./gradlew spotlessApply && git add -A && git commit -m x")
        self.assertEqual(verdict, "deny")
        self.assertIn("Run the formatter first", message)

    def test_unknown_directory_reminds(self):
        self.assertEqual(self.verdict('cd "$D" && git commit -m x')[0], "remind")

    def test_strictest_result_wins(self):
        self.git("add", "-A")
        self.assertEqual(self.verdict('git commit -m x; cd "$D" && git commit -m y')[0], "deny")

    def test_first_commit_in_new_repo_denied_when_unreviewed(self):
        root = self.new_repo("fresh")
        self.git("add", "-A", cwd=root)
        self.assertEqual(self.verdict(cwd=root)[0], "deny")

    def test_commit_from_module_subdirectory(self):
        self.git("add", "-A")
        self.assertEqual(self.verdict(cwd=self.root / "app")[0], "deny")
        self.review()
        self.assertEqual(self.verdict(cwd=self.root / "app")[0], "allow")

    def test_commit_without_the_kotlin_file_is_allowed(self):
        self.write("R.md", "x")
        for command in ("git add R.md && git commit -m x", "git commit -m x -- R.md", "git commit -am x",
                        "git add -u && git commit -m x"):
            with self.subTest(command):
                self.assertEqual(self.verdict(command)[0], "allow")

    def test_commit_only_paths_ignores_other_staged_files(self):
        self.write("R.md", "x")
        self.git("add", "-A")
        self.assertEqual(self.verdict("git commit -m x -- R.md")[0], "allow")
        self.assertEqual(self.verdict("git add R.md && git commit -m x")[0], "deny")

    def test_unstaged_in_same_command_is_allowed(self):
        self.git("add", "-A")
        self.assertEqual(self.verdict("git restore --staged app/A.kt && git commit -m x")[0], "allow")

    def test_paths_cover_directories_and_subdirectories(self):
        for command in ("git add app && git commit -m x", "git add . && git commit -m x",
                        "cd app && git add A.kt && git commit -m x",
                        'cd "$(git rev-parse --show-toplevel)" && git add -A && git commit -m x'):
            with self.subTest(command):
                self.assertEqual(self.verdict(command)[0], "deny")

    def test_dash_a_covers_modified_tracked_file(self):
        self.commit_all()
        self.write("app/A.kt", "class A2")
        self.assertEqual(self.verdict("git commit -am x")[0], "deny")

    def test_vietnamese_path_in_command(self):
        self.write("màn hình/Đăng nhập.kt", "class B")
        self.assertEqual(self.verdict("git add 'màn hình/Đăng nhập.kt' && git commit -m x")[0], "deny")

    def test_format_then_commit_of_docs_only_is_allowed(self):
        self.write("R.md", "x")
        self.assertEqual(
            self.verdict("./gradlew spotlessApply && git add R.md && git commit -m x")[0], "allow")

    def test_skip_with_formatter_says_so(self):
        self.review()
        verdict = self.verdict("./gradlew spotlessApply && git add -A && AE_SKIP_REVIEW=1 git commit -m x")
        self.assertEqual(verdict, ("ask", "Format the code and commit the result without an Android review?"))

    def conflict(self, *operation):
        self.commit_all()
        self.git("switch", "-qc", "side")
        self.write("app/A.kt", "class Side")
        self.commit_all()
        self.git("switch", "-q", "main")
        self.write("app/A.kt", "class Main")
        self.commit_all()
        with self.assertRaises(subprocess.CalledProcessError):
            self.git(*operation)
        self.write("app/A.kt", "class Resolved")
        self.git("add", "-A")

    def test_cherry_pick_in_progress_allowed(self):
        self.conflict("cherry-pick", "side")
        self.assertEqual(self.verdict("git commit --no-edit")[0], "allow")

    def test_rebase_in_progress_allowed(self):
        self.conflict("rebase", "side")
        self.assertEqual(self.verdict("git commit --no-edit")[0], "allow")

    def test_revert_in_progress_allowed(self):
        self.commit_all()
        for text in ("class One", "class Two"):
            self.write("app/A.kt", text)
            self.commit_all()
        with self.assertRaises(subprocess.CalledProcessError):
            self.git("revert", "--no-edit", "HEAD~1")
        self.write("app/A.kt", "class Resolved")
        self.git("add", "-A")
        self.assertEqual(self.verdict("git commit --no-edit")[0], "allow")

    def test_no_commit_allowed(self):
        self.assertEqual(decide([])[0], "allow")


if __name__ == "__main__":
    unittest.main()
