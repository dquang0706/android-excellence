import subprocess
import sys
import unittest

from helpers import SCRIPTS
from test_ae_hook import HookTestCase


class EndToEndTest(HookTestCase):
    def ledger(self, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / "review_ledger.py"), *args],
                              cwd=self.root, text=True, capture_output=True).stdout.splitlines()

    def commit_gate(self):
        return self.hook("commit-gate", tool_input={"command": "git add -A && git commit -m x"})

    def test_blocked_until_reviewed_then_blocked_again_after_edit(self):
        self.write("app/A.kt", "class A")
        self.assertEqual(self.commit_gate()["permissionDecision"], "deny")
        snapshot_id = self.ledger("snapshot")[0].split()[1]
        self.assertEqual(self.ledger("approve", snapshot_id), ["approved 1 file(s)"])
        self.assertIsNone(self.commit_gate())
        self.write("app/A.kt", "class A2")
        self.assertIn("app/A.kt", self.commit_gate()["permissionDecisionReason"])


if __name__ == "__main__":
    unittest.main()
