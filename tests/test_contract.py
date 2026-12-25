"""End-to-end CLI checks and edge cases for wheelawaycheck."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from wheelawaycheck import _entry_points, _validate_cases, main, run

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def cli(*args, cwd=ROOT):
    return subprocess.run(
        [sys.executable, str(ROOT / "wheelawaycheck.py"), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )


class TestCLI(unittest.TestCase):
    def test_version_and_module_entry(self):
        direct = cli("--version")
        module = subprocess.run(
            [sys.executable, "-m", "wheelawaycheck", "--version"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf8",
            timeout=60,
        )
        for result in (direct, module):
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "wheelawaycheck 0.1.0")

    def test_usage_error(self):
        result = cli("--invalid-option")
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage:", result.stderr.lower())

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)

    def wheel(self, metadata):
        p = self.root / "fixture-0.1-py3-none-any.whl"
        with zipfile.ZipFile(p, "w") as z:
            if metadata is not None:
                z.writestr("fixture-0.1.dist-info/entry_points.txt", metadata)
        return p

    def test_entry_point_metadata(self):
        p = self.wheel(
            "[console_scripts]\nDemo-1=fixture:main\n[gui_scripts]\nGUI=fixture:dialog\n"
        )
        self.assertEqual(_entry_points(p), {"Demo-1", "GUI"})
        for body in (
            None,
            "malformed",
            "[DEFAULT]\nkey=a\n[console_scripts]\ndemo=x:y\n",
            "[console_scripts]\na=x:y\na=y:z\n",
        ):
            with self.subTest(body=body), self.assertRaises(ValueError):
                _entry_points(self.wheel(body))
        p.write_bytes(b"bad wheel")
        with self.assertRaisesRegex(ValueError, "metadata"):
            _entry_points(p)

    def test_case_shape_and_command_boundaries(self):
        for value in (
            [],
            {},
            True,
            [{"argv": ["../cmd"], "exit": 0}],
            [{"argv": ["cmd", False], "exit": 0}],
            [{"argv": ["cmd"], "exit": 0.0}],
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                _validate_cases(value, {"cmd"})

    def test_strict_case_file(self):
        p = self.wheel("[console_scripts]\ndemo=x:y\n")
        f = self.root / "cases.json"
        for data in (
            '[{"argv":["demo"],"exit":0,"exit":1}]',
            "{",
            "null",
            "[]",
            "NaN",
            "Infinity",
            "1e999",
            '[{"argv":["demo"],"exit":0.0}]',
        ):
            f.write_text(data, encoding="utf8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(p), "--cases", str(f)]), 2)

    def test_summary_and_json_preserve_failed_expectations(self):
        results = [{"argv": ["demo"], "ok": False, "exit": 1, "stdout": "", "stderr": "failed"}]
        args = ["demo.whl", "--cases", str(EXAMPLES / "self-test.json")]
        with (
            patch("wheelawaycheck.run", return_value=results),
            redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(main([*args, "--summary"]), 1)
        self.assertEqual(out.getvalue().strip(), "REVIEW  matched=0  total=1")
        with (
            patch("wheelawaycheck.run", return_value=results),
            redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(main([*args, "--json"]), 1)
        self.assertEqual(json.loads(out.getvalue()), results)

    def test_missing_executable_after_install(self):
        p = self.wheel("[console_scripts]\ndemo=x:y\n")
        with (
            patch("wheelawaycheck.venv.EnvBuilder.create"),
            patch("wheelawaycheck.subprocess.run"),
            self.assertRaisesRegex(ValueError, "entry point absent"),
        ):
            run(p, [{"argv": ["demo"], "exit": 0}])
