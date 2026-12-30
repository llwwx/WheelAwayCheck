import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from wheelawaycheck import _mismatches, _validate_cases, run


class Streams(unittest.TestCase):
    @staticmethod
    def compare(stdout, expected):
        proc = subprocess.CompletedProcess(["demo"], 0, stdout, "")
        return _mismatches({"exit": 0, "stdout_json": expected}, proc)

    def test_objects_ignore_key_order_and_whitespace(self):
        self.assertEqual(self.compare(' {\n"b":true,"a":[2]}\n', {"a": [2], "b": True}), [])

    def test_type_and_array_order_are_preserved(self):
        for text, expected in (("true", 1), ("1.0", 1), ("[2,1]", [1, 2]), ("null", "null")):
            self.assertEqual(self.compare(text, expected), ["stdout_json"])
        self.assertEqual(self.compare("null", None), [])

    def test_invalid_output_is_a_case_failure(self):
        for text in ("", "diagnostic\n{}", '{"k":0,"k":1}', "1e999", "NaN", "-Infinity"):
            self.assertEqual(self.compare(text, {}), ["stdout_json"])

    def test_independent_expectations(self):
        case = dict(exit=2, stdout_contains="hello", stderr_contains="err", stdout_json={})
        process = subprocess.CompletedProcess(["tool"], 1, "[]", "")
        self.assertEqual(
            _mismatches(case, process),
            ["exit", "stdout_contains", "stderr_contains", "stdout_json"],
        )

    def test_malformed_stream_expectations_rejected_early(self):
        for patch in (dict(stdin=None), dict(stderr_contains=True), dict(stdout_json=float("nan"))):
            with self.assertRaisesRegex(ValueError, "case 0"):
                _validate_cases([dict(argv=["demo"], exit=0, **patch)], {"demo"})

    def test_foreign_wheel_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            wheel = Path(d) / "echo_fixture-0.1-py3-none-any.whl"
            dist = "echo_fixture-0.1.dist-info/"
            with zipfile.ZipFile(wheel, "w") as z:
                z.writestr(
                    "echo_fixture.py",
                    "import json,sys\ndef main():\n    print('diagnostic',file=sys.stderr)\n    print(json.dumps({'line':sys.stdin.readline().strip()}))\n",
                )
                z.writestr(
                    dist + "METADATA", "Metadata-Version: 2.1\nName: echo-fixture\nVersion: 0.1\n"
                )
                z.writestr(
                    dist + "WHEEL", "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
                )
                z.writestr(
                    dist + "entry_points.txt", "[console_scripts]\nchecked-echo=echo_fixture:main\n"
                )
                z.writestr(dist + "RECORD", "")
            case = dict(
                argv=["checked-echo"],
                exit=0,
                stdin="树\n",
                stdout_json={"line": "树"},
                stderr_contains="diagnostic",
            )
            a, b = run(wheel, [case, dict(case, stdin="", stderr_contains="missing")])
            self.assertTrue(a["ok"])
            self.assertEqual(a["mismatches"], [])
            self.assertFalse(b["ok"])
            self.assertEqual(b["mismatches"], ["stderr_contains", "stdout_json"])
