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
