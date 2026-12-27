"""Tests for tools/check_repo_layout.py against synthetic repositories."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import check_repo_layout as layout  # noqa: E402

CONTRACT = """{
  "version": 1,
  "required": ["README.md"],
  "root": {"allow": ["*.md", "*.yml"], "deny": ["*.py"]},
  "directories": {"docs": {"allow": ["*.md"]}}
}
"""


class TrackedFilesTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "README.md").write_text("# t\n", encoding="utf-8")
        (self.root / ".repo-layout.yml").write_text(CONTRACT, encoding="utf-8")
        (self.root / "docs").mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "test")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def commit_all(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "fixture")

    def test_hebrew_filename_is_listed_unquoted(self):
        # core.quotePath (the default) would return the name as an escaped
        # octal string such as "docs/\327\220.md", which matches no pattern.
        name = "docs/\u05d0\u05d5\u05d3\u05d5\u05ea.md"
        (self.root / name).write_text("# \u05d0\u05d5\u05d3\u05d5\u05ea\n", encoding="utf-8")
        self.commit_all()
        self.assertIn(name, layout.tracked_files(self.root))

    def test_hebrew_document_passes_the_layout_check(self):
        (self.root / "docs" / "\u05d0\u05d5\u05d3\u05d5\u05ea.md").write_text(
            "# \u05d0\u05d5\u05d3\u05d5\u05ea\n", encoding="utf-8"
        )
        self.commit_all()
        self.assertEqual(layout.check(self.root), [])

    def test_root_python_file_is_still_denied(self):
        (self.root / "script.py").write_text("x = 1\n", encoding="utf-8")
        self.commit_all()
        violations = layout.check(self.root)
        self.assertEqual(len(violations), 1)
        self.assertIn("denied at repository root", violations[0])


if __name__ == "__main__":
    unittest.main()
