import argparse
import configparser
import json
import os
import subprocess
import tempfile
import venv
import zipfile
from pathlib import Path, PurePosixPath


def _entry_points(wheel):
    """Only entries declared by the target wheel count as smoke-test commands."""
    try:
        with zipfile.ZipFile(wheel) as z:
            names = [
                name
                for name in z.namelist()
                if len(PurePosixPath(name).parts) == 2
                and PurePosixPath(name).parts[0].endswith(".dist-info")
                and PurePosixPath(name).name == "entry_points.txt"
            ]
            if len(names) != 1:
                raise ValueError("wheel must contain one entry_points.txt")
            metadata = configparser.ConfigParser(interpolation=None)
            metadata.optionxform = str
            metadata.read_string(z.read(names[0]).decode("utf8"))
            if metadata.defaults():
                raise ValueError("wheel entry point defaults are not supported")
    except (zipfile.BadZipFile, configparser.Error, UnicodeError) as exc:
        raise ValueError("invalid wheel entry point metadata") from exc
    return {
        key
        for section in ("console_scripts", "gui_scripts")
        if metadata.has_section(section)
        for key in metadata[section]
    }


def _validate_cases(cases, entry_points):
    if not isinstance(cases, list) or not cases:
        raise ValueError("nonempty cases")
    for index, c in enumerate(cases):
        if not isinstance(c, dict):
            raise ValueError(f"case {index}: object required")
        args = c.get("argv")
        expected = c.get("exit")
        if (
            not isinstance(args, list)
            or not args
            or any(not isinstance(x, str) or "\0" in x for x in args)
            or not args[0].replace("-", "").replace("_", "").isalnum()
            or type(expected) is not int
            or not isinstance(c.get("stdout_contains", ""), str)
        ):
            raise ValueError(f"case {index}: invalid argv, exit or stdout_contains")
        for field in ("stdin", "stderr_contains"):
            if field in c and not isinstance(c[field], str):
                raise ValueError(f"case {index}: {field} must be text")
        if "stdout_json" in c:
            try:
                _canonical(c["stdout_json"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"case {index}: invalid stdout_json") from exc
        if args[0] not in entry_points:
            raise ValueError(f"case {index}: not an entry point declared by wheel: {args[0]}")


def _canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))


def _mismatches(case, process):
    failed = []
    if case["exit"] != process.returncode:
        failed.append("exit")
    for stream in ("stdout", "stderr"):
        field = stream + "_contains"
        if field in case and case[field] not in getattr(process, stream):
            failed.append(field)
    if "stdout_json" in case:
        try:
            actual = _canonical(_read_json(process.stdout))
        except (ValueError, RecursionError):
            failed.append("stdout_json")
        else:
            if actual != _canonical(case["stdout_json"]):
                failed.append("stdout_json")
    return failed


def _child_env(bins):
    # Do not allow host Python or pip configuration to redirect the install
    # or contaminate import resolution in the environment being tested.
    clean = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "PIP_"))}
    clean.update(
        PYTHONUTF8="1",
        PYTHONIOENCODING="utf-8",
        PYTHONNOUSERSITE="1",
        PIP_NO_INDEX="1",
        PIP_CONFIG_FILE=os.devnull,
        PIP_DISABLE_PIP_VERSION_CHECK="1",
    )
    clean["PATH"] = str(bins) + os.pathsep + clean.get("PATH", "")
    return clean


def run(wheel, cases):
    wheel = Path(wheel).resolve()
    if wheel.suffix != ".whl" or not wheel.is_file():
        raise ValueError("wheel file required")
    _validate_cases(cases, _entry_points(wheel))
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        env = root / "venv"
        venv.EnvBuilder(with_pip=True).create(env)
        bins = env / ("Scripts" if os.name == "nt" else "bin")
        py = bins / ("python.exe" if os.name == "nt" else "python")
        work = root / "foreign"
        work.mkdir()
        clean = _child_env(bins)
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
            executable = bins / (args[0] + (".exe" if os.name == "nt" else ""))
            if not executable.is_file():
                raise ValueError("entry point absent: " + args[0])
            p = subprocess.run(
                [str(executable), *args[1:]],
                cwd=work,
                env=clean,
                input=c.get("stdin", ""),
                capture_output=True,
                text=True,
                encoding="utf8",
                timeout=30,
            )
            failed = _mismatches(c, p)
            row = {
                "argv": args,
                "exit": p.returncode,
                "ok": not failed,
                "stdout": p.stdout,
                "stderr": p.stderr,
            }
            if any(key in c for key in ("stdin", "stderr_contains", "stdout_json")):
                row["mismatches"] = failed
            results.append(row)
        return results


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _finite_number(token):
    import math

    value = float(token)
    if not math.isfinite(value):
        raise ValueError("nonfinite JSON number")
    return value


def _read_json(text):
    import json

    return json.loads(
        text,
        object_pairs_hook=_unique_object,
        parse_constant=_finite_number,
        parse_float=_finite_number,
    )


def main(argv=None):
    a = argparse.ArgumentParser(
        description="Test a built wheel in a fresh venv and foreign working directory."
    )
    a.add_argument("--version", action="version", version="wheelawaycheck 0.1.0")
    a.add_argument("wheel", type=Path)
    a.add_argument("--cases", type=Path, required=True)
    output = a.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="Print full JSON (default)")
    output.add_argument("--summary", action="store_true", help="Print only a one-line summary")
    ns = a.parse_args(argv)
    try:
        r = run(ns.wheel, _read_json(ns.cases.read_text(encoding="utf8")))
        matched = sum(x["ok"] for x in r)
        if ns.summary:
            verdict = "PASS" if matched == len(r) else "REVIEW"
            print(f"{verdict}  matched={matched}  total={len(r)}")
        else:
            print(json.dumps(r, indent=2))
        return 0 if matched == len(r) else 1
    except (ValueError, OSError, RecursionError, subprocess.SubprocessError) as e:
        print("error:", e)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
