"""Verify the installed smoke checker against its own built wheel."""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

exe = shutil.which("wheelawaycheck")
if not exe:
    raise SystemExit("installed CLI not found")
dist = Path(__file__).resolve().parents[1] / "dist"
wheels = list(dist.glob("*.whl"))
if len(wheels) != 1:
    raise SystemExit("expected one built wheel")
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    cases = root / "cases.json"

    def run(command, expected, stdout_contains):
        cases.write_text(
            json.dumps([{"argv": command, "exit": 0, "stdout_contains": stdout_contains}]),
            encoding="utf8",
        )
        p = subprocess.run(
            [exe, str(wheels[0]), "--cases", str(cases)],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf8",
            timeout=160,
        )
        if p.returncode != expected:
            raise SystemExit(p.stderr or p.stdout or f"unexpected exit {p.returncode}")
        return p

    result = run(["wheelawaycheck", "--help"], 0, "--cases")
    if not json.loads(result.stdout)[0]["ok"]:
        raise SystemExit("installed self-check failed")
    run(["python", "--version"], 2, "")
print("Installed CLI: declared wheel entry tested, unrelated interpreter rejected")
