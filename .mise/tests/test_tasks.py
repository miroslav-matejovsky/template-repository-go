"""Unit tests for project-local mise tasks."""

import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

# Import local task files without executing their command-line entry points.
TASKS_DIRECTORY = Path(__file__).resolve().parent.parent / "tasks"
sys.path.insert(0, str(TASKS_DIRECTORY))

import doctor


class DoctorTests(unittest.TestCase):
    def write_versions(self, root, go_mod_version, mise_version):
        (root / ".mise").mkdir()
        (root / "go.mod").write_text(
            f"module example.com/app\n\ngo {go_mod_version}\n", encoding="utf-8",
        )
        (root / ".mise" / "config.toml").write_text(
            f'[tools]\ngo = "{mise_version}"\n', encoding="utf-8",
        )

    def test_project_root_prefers_mise_project_root(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"MISE_PROJECT_ROOT": directory}, clear=False):
                self.assertEqual(doctor.project_root(), Path(directory))
        with patch.dict(os.environ, {"MISE_PROJECT_ROOT": ""}, clear=False):
            self.assertEqual(doctor.project_root(), Path.cwd())

    def test_reports_missing_tools(self):
        available = {"go": "/usr/bin/go"}
        self.assertEqual(
            doctor.missing_tools(["go", "gh"], which=available.get), ["gh"],
        )

    def test_go_versions_must_share_language_version(self):
        cases = [("1.27.3", "1.27.4", False), ("1.27", "1.27.4", False), ("1.26.1", "1.27.4", True)]
        for go_mod_version, mise_version, mismatch in cases:
            with self.subTest(go_mod=go_mod_version, mise=mise_version):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    self.write_versions(root, go_mod_version, mise_version)
                    problem = doctor.go_version_problem(root)
                    self.assertEqual(problem is not None, mismatch, problem)

    def test_missing_go_versions_are_problems(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_versions(root, "1.27.3", "1.27.4")
            (root / "go.mod").write_text("module example.com/app\n", encoding="utf-8")
            self.assertIn("go.mod", doctor.go_version_problem(root))

    @unittest.skipIf(sys.platform == "win32", "executable bits are not used on Windows")
    def test_reports_task_scripts_without_executable_bit(self):
        with tempfile.TemporaryDirectory() as directory:
            tasks = Path(directory)
            (tasks / "ok.py").touch(mode=0o755)
            (tasks / "broken.py").touch(mode=0o644)
            (tasks / "README.md").touch(mode=0o644)
            self.assertEqual(doctor.non_executable_tasks(tasks), [tasks / "broken.py"])

    def test_diagnose_fails_when_any_check_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_versions(root, "1.26", "1.27.4")
            (root / ".mise" / "tasks").mkdir()
            with contextlib.redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(doctor.diagnose(root, which=lambda name: name), 1)
            self.assertIn("FAIL: Go version", stdout.getvalue())
            self.assertIn("1.26", stdout.getvalue())

    def test_diagnose_passes_healthy_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_versions(root, "1.27.3", "1.27.4")
            (root / ".mise" / "tasks").mkdir()
            with contextlib.redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(doctor.diagnose(root, which=lambda name: name), 0)
            output = stdout.getvalue()
            self.assertIn("ok: tools on PATH", output)
            self.assertIn("ok: Go version", output)
            self.assertNotIn("FAIL", output)


if __name__ == "__main__":
    unittest.main()
