import itertools
import re
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401  (puts scripts/ on the path)

from render_skeleton import OPTIONS, render


class RenderSkeletonTest(unittest.TestCase):
    def files(self, *options):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        return {str(p.relative_to(root)): p.read_text(encoding="utf-8") for p in render(root, set(options))}

    def test_every_combination_is_complete(self):
        for size in range(len(OPTIONS) + 1):
            for options in itertools.combinations(sorted(OPTIONS), size):
                files = self.files(*options)
                text = "\n".join(files.values())
                with self.subTest(options):
                    self.assertNotRegex(text, r"\{\{|>>>|<<<")
                    for module in re.findall(r'include\(":([\w:]+)"\)', files["settings.gradle.kts"]):
                        self.assertIn(f"{module.replace(':', '/')}/build.gradle.kts", files)

    def test_every_catalog_reference_exists(self):
        files = self.files(*OPTIONS)
        catalog = files["gradle/libs.versions.toml"]
        aliases = set(re.findall(r"^([\w-]+) = \{", catalog, re.M))
        for path, text in files.items():
            used = re.findall(r"libs\.(?:plugins\.)?((?:\w+\.)*\w+)\)", text) + re.findall(r'library\("([\w.]+)"\)', text)
            for name in used:
                with self.subTest(path=path, name=name):
                    self.assertIn(name.replace(".", "-"), aliases)

    def test_options_add_only_their_modules(self):
        self.assertNotIn("core/data/build.gradle.kts", self.files())
        self.assertIn("core/data/build.gradle.kts", self.files("database"))
        self.assertNotIn("core/network/build.gradle.kts", self.files("database"))
        self.assertIn(".editorconfig", self.files("spotless"))
        self.assertNotIn(".editorconfig", self.files("network"))

    def test_kotlin_android_plugin_is_not_applied(self):
        self.assertNotIn("org.jetbrains.kotlin.android", "\n".join(self.files(*OPTIONS).values()))


if __name__ == "__main__":
    unittest.main()
