import os
import tempfile
import time
import unittest
from pathlib import Path

import helpers  # noqa: F401  (puts scripts/ on the path)

from ae_state import is_known, prune, remember, reset_main


class StateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)

    def test_remembers_per_session_and_agent(self):
        remember(self.data, "s1", None, "android-compose")
        remember(self.data, "s1", None, "android-testing")
        self.assertTrue(is_known(self.data, "s1", None, "android-compose"))
        self.assertTrue(is_known(self.data, "s1", None, "android-testing"))
        self.assertFalse(is_known(self.data, "s1", "a1", "android-compose"))
        self.assertFalse(is_known(self.data, "s2", None, "android-compose"))

    def test_reset_main_keeps_agents(self):
        remember(self.data, "s1", None, "android-compose")
        remember(self.data, "s1", "a1", "android-compose")
        reset_main(self.data, "s1")
        self.assertFalse(is_known(self.data, "s1", None, "android-compose"))
        self.assertTrue(is_known(self.data, "s1", "a1", "android-compose"))

    def test_reset_main_without_state(self):
        reset_main(self.data, "never-seen")

    def test_prune_removes_only_old_sessions(self):
        remember(self.data, "old", None, "x")
        remember(self.data, "new", None, "x")
        past = time.time() - 15 * 86400
        os.utime(self.data / "state" / "old", (past, past))
        prune(self.data)
        self.assertEqual([p.name for p in (self.data / "state").iterdir()], ["new"])


if __name__ == "__main__":
    unittest.main()
