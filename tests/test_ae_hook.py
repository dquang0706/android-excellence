import json
import os
import subprocess
import sys
import unittest

from helpers import SCRIPTS, RepoTestCase

from ae_hook import skill_for
from review_ledger import approve, snapshot

CARD = SCRIPTS.parent / "hooks" / "core-rules.md"


class HookTestCase(RepoTestCase):
    def raw(self, event, stdin, env=None):
        return subprocess.run([sys.executable, str(SCRIPTS / "ae_hook.py"), event],
                              input=stdin, text=True, capture_output=True, cwd=self.tmp, env=env)

    def hook(self, event, env=None, **payload):
        payload = {"session_id": "s1", "cwd": str(self.root), **payload}
        result = self.raw(event, json.dumps(payload), env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else None


class CommitGateHookTest(HookTestCase):
    def commit(self, command="git add -A && git commit -m x"):
        return self.hook("commit-gate", tool_name="Bash", tool_input={"command": command})

    def test_deny_output_shape(self):
        self.write("A.kt", "class A")
        output = self.commit()
        self.assertEqual(output["hookEventName"], "PreToolUse")
        self.assertEqual(output["permissionDecision"], "deny")
        self.assertIn("A.kt", output["permissionDecisionReason"])

    def test_ask_output_shape(self):
        self.write("A.kt", "class A")
        output = self.commit("git add -A && AE_SKIP_REVIEW=1 git commit -m x")
        self.assertEqual(output["permissionDecision"], "ask")

    def test_remind_has_no_permission_decision(self):
        output = self.commit('cd "$D" && git commit -m x')
        self.assertNotIn("permissionDecision", output)
        self.assertIn("android-review", output["additionalContext"])

    def test_allow_prints_nothing(self):
        self.assertIsNone(self.commit())
        self.assertIsNone(self.commit("git status"))

    def test_malformed_stdin_exits_0_silently(self):
        for stdin in ("", "not json", "[]", "{}"):
            result = self.raw("commit-gate", stdin)
            self.assertEqual((result.returncode, result.stdout), (0, ""), stdin)

    def test_unknown_event_exits_0(self):
        result = self.raw("nope", "{}")
        self.assertEqual((result.returncode, result.stdout), (0, ""))


class CommitCheckHookTest(HookTestCase):
    """After the command ran: did it commit Kotlin the gate could not see?"""

    def setUp(self):
        super().setUp()
        self.env = {**os.environ, "CLAUDE_PLUGIN_DATA": str(self.tmp / "data")}

    def check(self, command="git add -A && git commit -m x", **payload):
        return self.hook("commit-check", self.env, tool_name="Bash", tool_input={"command": command},
                         **{"duration_ms": 1000, **payload})

    def commit_kotlin(self, text="class A"):
        self.write("A.kt", text)
        self.commit_all()

    def test_reports_unreviewed_kotlin_in_new_commit_once(self):
        self.commit_kotlin()
        output = self.check()
        self.assertEqual(output["hookEventName"], "PostToolUse")
        self.assertIn("A.kt", output["additionalContext"])
        self.assertIsNone(self.check())

    def test_reviewed_commit_is_silent(self):
        self.write("A.kt", "class A")
        approve(self.root, snapshot(self.root))
        self.commit_all()
        self.assertIsNone(self.check())

    def test_covers_every_commit_made_by_the_command(self):
        self.commit_kotlin()
        self.write("R.md", "x")
        self.commit_all()
        self.assertIn("A.kt", self.check()["additionalContext"])

    def test_unparsed_commit_form_is_still_checked(self):
        self.commit_kotlin()
        self.assertIsNotNone(self.check("my-wrapper git commit -m x"))

    def test_old_commit_is_not_reported(self):
        self.write("A.kt", "class A")
        self.commit_all(date="2020-01-01T00:00:00Z")
        self.assertIsNone(self.check())

    def test_skipped_commit_is_not_reported(self):
        self.commit_kotlin()
        self.assertIsNone(self.check("AE_SKIP_REVIEW=1 git commit -m x"))

    def test_other_commands_and_projects_are_silent(self):
        self.commit_kotlin()
        self.assertIsNone(self.check("git status"))
        jvm = self.new_repo("jvm", android=False)
        self.write("A.kt", "class A", jvm)
        self.commit_all(jvm)
        self.assertIsNone(self.check(cwd=str(jvm)))


class RulesCardTest(HookTestCase):
    def test_session_start_injects_card_for_every_source(self):
        for source in ("startup", "resume", "clear", "compact", "fork"):
            with self.subTest(source):
                output = self.hook("session-start", source=source)
                self.assertEqual(output["hookEventName"], "SessionStart")
                self.assertEqual(output["additionalContext"], CARD.read_text(encoding="utf-8"))

    def test_subagent_start_injects_card_for_general_purpose(self):
        output = self.hook("subagent-start", agent_id="a1", agent_type="general-purpose")
        self.assertEqual(output["hookEventName"], "SubagentStart")
        self.assertIn("android-review", output["additionalContext"])

    def test_subagent_start_skips_read_only_agents(self):
        for agent in ("Explore", "Plan", "android-excellence:android-reviewer"):
            with self.subTest(agent):
                self.assertIsNone(self.hook("subagent-start", agent_id="a1", agent_type=agent))

    def test_no_card_outside_android_project(self):
        jvm = self.new_repo("jvm", android=False)
        self.assertIsNone(self.hook("session-start", source="startup", cwd=str(jvm)))
        self.assertIsNone(self.hook("session-start", source="startup", cwd=str(self.tmp)))

    def test_card_is_at_most_40_lines(self):
        self.assertLessEqual(len(CARD.read_text(encoding="utf-8").splitlines()), 40)


class SkillReminderTest(HookTestCase):
    def setUp(self):
        super().setUp()
        self.env = {**os.environ, "CLAUDE_PLUGIN_DATA": str(self.tmp / "data")}

    def edit(self, path="feature/FooViewModel.kt", text="class Foo", **payload):
        output = self.hook("kotlin-edit", self.env, tool_name="Edit",
                           tool_input={"file_path": str(self.root / path), "new_string": text},
                           **payload)
        if output is None:
            return None
        self.assertNotIn("permissionDecision", output)
        return output["additionalContext"]

    def load(self, skill, **payload):
        self.assertIsNone(self.hook("skill-loaded", self.env, tool_name="Skill",
                                    tool_input={"skill": skill}, **payload))

    def test_skill_for(self):
        table = [
            ("core/data/build.gradle.kts", "@Composable", "android-modularization"),
            ("app/src/test/FooViewModelTest.kt", "", "android-testing"),
            ("app/src/androidTest/FooTest.kt", "@Composable", "android-testing"),
            ("feature/x/FooScreen.kt", "@Composable\nfun Foo()", "android-compose"),
            ("feature/x/FooViewModel.kt", "", "android-architecture"),
            ("core/data/OfflineFirstFooRepository.kt", "", "android-architecture"),
            ("core/model/Foo.kt", "", "kotlin-conventions"),
            ("latest/Foo.kt", "", "kotlin-conventions"),
            ("README.md", "@Composable", None),
        ]
        for path, content, expected in table:
            with self.subTest(path):
                self.assertEqual(skill_for(path, content), expected)

    def test_reminds_once_per_skill(self):
        self.assertEqual(self.edit(), (
            "This file is covered by android-excellence:android-architecture, which is not loaded "
            "yet. Load it now and check this edit against it before continuing."))
        self.assertIsNone(self.edit())
        self.assertIn("kotlin-conventions", self.edit("core/Foo.kt"))

    def test_write_tool_content_is_used(self):
        output = self.hook("kotlin-edit", self.env, tool_name="Write", tool_input={
            "file_path": str(self.root / "ui/New.kt"), "content": "@Composable fun A() {}"})
        self.assertIn("android-compose", output["additionalContext"])

    def test_no_reminder_after_skill_loaded(self):
        for name in ("android-excellence:android-architecture", "android-architecture"):
            with self.subTest(name):
                self.load(name, session_id=name)
                self.assertIsNone(self.edit(session_id=name))

    def test_subagent_is_reminded_even_if_main_loaded_skill(self):
        self.load("android-excellence:android-architecture")
        self.assertIsNotNone(self.edit(agent_id="a1"))
        self.assertIsNone(self.edit())

    def test_reminds_again_after_compact(self):
        for source in ("compact", "clear"):
            with self.subTest(source):
                self.load("android-excellence:android-architecture")
                self.hook("session-start", self.env, source=source)
                self.assertIsNotNone(self.edit())

    def test_resume_keeps_state(self):
        self.load("android-excellence:android-architecture")
        self.hook("session-start", self.env, source="resume")
        self.assertIsNone(self.edit())

    def test_edit_to_existing_compose_file_matches_on_disk_content(self):
        self.write("ui/Card.kt", "@Composable\nfun Card() {}")
        self.assertIn("android-compose", self.edit("ui/Card.kt", "val x = 1"))

    def test_project_comes_from_file_not_cwd(self):
        jvm = self.new_repo("jvm", android=False)
        self.assertIsNotNone(self.edit(cwd=str(jvm)))
        self.assertIsNone(self.edit(str(jvm / "FooRepository.kt")))

    def test_new_directory_does_not_exist_yet(self):
        self.assertIsNotNone(self.edit("brand/new/dir/FooRepository.kt"))

    def test_without_data_directory_does_nothing(self):
        self.env.pop("CLAUDE_PLUGIN_DATA")
        self.assertIsNone(self.edit())


if __name__ == "__main__":
    unittest.main()
