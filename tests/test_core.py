import tempfile
import unittest
import zipfile
from pathlib import Path

from wheelawaycheck import run


class TestWheel(unittest.TestCase):
    def test_actual_install(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fixture_away-0.1.0-py3-none-any.whl"
            dist = "fixture_away-0.1.0.dist-info/"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr(
                    "fixture_away.py", "def main():\n    print('outside checkout')\n    return 0\n"
                )
                z.writestr(
                    dist + "METADATA", "Metadata-Version: 2.1\nName: fixture-away\nVersion: 0.1.0\n"
                )
                z.writestr(
                    dist + "WHEEL",
                    "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
                )
                z.writestr(
                    dist + "entry_points.txt", "[console_scripts]\naway-demo = fixture_away:main\n"
                )
                z.writestr(dist + "RECORD", "")
            rows = run(
                p,
                [
                    {"argv": ["away-demo"], "exit": 0, "stdout_contains": "outside checkout"},
                    {"argv": ["away-demo"], "exit": 1},
                ],
            )
            self.assertEqual([r["ok"] for r in rows], [True, False])

    def test_missing(self):
        with self.assertRaises(ValueError):
            run("missing.whl", [])

    def test_cases_must_name_declared_entry_point(self):
        # A fresh venv has python and pip unrelated to the target wheel.
        # They must not be accepted as evidence the wheel's command works.
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fixture-0.1.0-py3-none-any.whl"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr(
                    "fixture-0.1.0.dist-info/entry_points.txt",
                    "[console_scripts]\nfixture = fixture:main\n",
                )
            for command in ("python", "pip"):
                with (
                    self.subTest(command=command),
                    self.assertRaisesRegex(ValueError, "not an entry point declared by wheel"),
                ):
                    run(p, [{"argv": [command, "--version"], "exit": 0}])

    def test_all_cases_validated_before_installation(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fixture-0.1.0-py3-none-any.whl"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr(
                    "fixture-0.1.0.dist-info/entry_points.txt",
                    "[console_scripts]\nfixture = fixture:main\n",
                )
            for bad in (
                None,
                {},
                {"argv": ["fixture"]},
                {"argv": ["fixture"], "exit": True},
                {"argv": ["fixture"], "exit": 0, "stdout_contains": 123},
                {"argv": ["fixture", "\0"], "exit": 0},
            ):
                with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "case 1"):
                    run(p, [{"argv": ["fixture"], "exit": 0}, bad])

    def test_host_python_and_pip_config_are_not_inherited(self):
        import os
        from unittest.mock import patch

        from wheelawaycheck import _child_env

        with patch.dict(os.environ, {"PYTHONHOME": "wrong", "PIP_TARGET": "wrong"}):
            clean = _child_env(Path("bin"))
            self.assertNotIn("PYTHONHOME", clean)
            self.assertNotIn("PIP_TARGET", clean)
            self.assertEqual(clean["PIP_CONFIG_FILE"], os.devnull)
            self.assertEqual(clean["PYTHONUTF8"], "1")
