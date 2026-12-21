import argparse
import json
import os
import subprocess
import tempfile
import venv
from pathlib import Path


def run(wheel, cases):
    wheel = Path(wheel).resolve()
    if wheel.suffix != ".whl" or not wheel.is_file():
        raise ValueError("wheel file required")
    if not isinstance(cases, list) or not cases:
        raise ValueError("nonempty cases")
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        env = root / "venv"
        venv.EnvBuilder(with_pip=True).create(env)
        bins = env / ("Scripts" if os.name == "nt" else "bin")
        py = bins / ("python.exe" if os.name == "nt" else "python")
        work = root / "foreign"
        work.mkdir()
        clean = dict(os.environ)
        clean.pop("PYTHONPATH", None)
        clean["PIP_NO_INDEX"] = "1"
        clean["PATH"] = str(bins) + os.pathsep + clean.get("PATH", "")
        subprocess.run(
            [str(py), "-m", "pip", "install", "--no-index", "--no-deps", str(wheel)],
            cwd=work,
            env=clean,
            check=True,
            capture_output=True,
            timeout=120,
        )
        results = []
        for c in cases:
            args = c["argv"]
            expected = c["exit"]
            if (
                not isinstance(args, list)
                or not args
                or any(not isinstance(x, str) for x in args)
                or not args[0].replace("-", "").replace("_", "").isalnum()
                or type(expected) is not int
            ):
                raise ValueError("invalid case")
            executable = bins / (args[0] + (".exe" if os.name == "nt" else ""))
            if not executable.is_file():
                raise ValueError("entry point absent: " + args[0])
            p = subprocess.run(
                [str(executable), *args[1:]],
                cwd=work,
                env=clean,
                capture_output=True,
                text=True,
                encoding="utf8",
                timeout=30,
            )
            results.append(
                {
                    "argv": args,
                    "exit": p.returncode,
                    "ok": p.returncode == expected and c.get("stdout_contains", "") in p.stdout,
                    "stdout": p.stdout,
                    "stderr": p.stderr,
                }
            )
        return results


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("wheel", type=Path)
    a.add_argument("--cases", type=Path, required=True)
    ns = a.parse_args(argv)
    try:
        r = run(ns.wheel, json.loads(ns.cases.read_text(encoding="utf8")))
        print(json.dumps(r, indent=2))
        return 0 if all(x["ok"] for x in r) else 1
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        print("error:", e)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
