import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills/android-ci"
BUILD = (SKILL / "references/build.yml").read_text(encoding="utf-8")
OPTIONAL = (SKILL / "references/optional-jobs.md").read_text(encoding="utf-8")


class CiTemplateTest(unittest.TestCase):
    def test_the_checks_run_in_order(self):
        tasks = re.findall(r"^\s+run: \./gradlew (\w+)", BUILD, re.M)
        self.assertEqual(tasks, ["spotlessCheck", "lint", "test", "assembleDebug", "assembleRelease"])

    def test_the_build_workflow_cannot_write_or_read_secrets(self):
        self.assertEqual(re.findall(r"^permissions:\n((?:  .+\n)+)", BUILD, re.M), ["  contents: read\n"])
        self.assertNotIn(": write", BUILD)
        self.assertNotIn("secrets.", BUILD + OPTIONAL)
        self.assertNotIn("pull_request_target", BUILD + OPTIONAL)

    def test_failures_are_not_hidden(self):
        self.assertNotRegex(BUILD + OPTIONAL, r"continue-on-error|\|\| true")

    def test_runs_are_bounded(self):
        self.assertIn("cancel-in-progress: true", BUILD)
        for text in (BUILD, OPTIONAL):
            self.assertEqual(text.count("runs-on:"), text.count("timeout-minutes:"))

    def test_every_gradle_setup_uses_the_open_source_cache(self):
        for text in (BUILD, OPTIONAL):
            self.assertEqual(text.count("gradle/actions/setup-gradle@"), text.count("cache-provider: basic"))

    def test_action_versions_agree(self):
        versions = {}
        for action, version in re.findall(r"uses: ([\w./-]+)@(\S+)", BUILD + OPTIONAL):
            versions.setdefault(action, set()).add(version)
        for action, found in versions.items():
            with self.subTest(action):
                self.assertEqual(len(found), 1)


if __name__ == "__main__":
    unittest.main()
