<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="examples/">Examples</a> · <a href="tests/">Tests</a></p>

<p align="center"><img src="assets/banner.svg" alt="A wheel moves from the build directory to a temporary environment without dependencies." width="960"></p>

<h1 align="center">WheelAwayCheck</h1>

<p align="center"><strong>Check the installed command, including the errors your users should see.</strong></p>

**One minute with `build` installed** · Install the wheel in a temporary environment and check the version. The [second case](examples/diagnostics.json) passes only when the command exits `2` and mentions `--cases` on stderr.

```bash
python -m build
python wheelawaycheck.py dist/wheelawaycheck-0.1.0-py3-none-any.whl --cases examples/diagnostics.json --summary
```

```text
PASS  matched=2  total=2
```

The last line is the checker’s verdict. Only use trusted wheels. The temporary environment installs the wheel without its dependencies.

<p align="center"><img src="assets/badges.svg" alt="Python 3.11+ · Dependencies 0 · Version 0.1.0 · Ruff 0.17.8 · License 0BSD" width="635"></p>

[Quick start](#quick-start) · [Integration](#integration) · [Data contract](#data-contract) · [CLI reference](#cli-reference) · [Scope and limits](#scope-and-limits) · [Development and verification](#development-and-verification)

## Why WheelAwayCheck?

Use WheelAwayCheck to test its own wheel. The first case expects a version response. The second intentionally passes an invalid option and expects exit `2`. Both cases succeed when their actual exits match.

- A command imports code available only in the source directory.
- A packaging edit drops the declared console entry.
- The process exits zero but omits the text promised to downstream scripts.

![The second command is expected to exit with 2 and mention --cases on stderr.](assets/concept.svg)

## Quick start

From the repository root, use Python 3.11+ · standard library only.

The demonstration also runs [a deliberately wrong expectation](examples/mismatch.json). It expects `1` for a command that returns `0`, so the checker exits `1`.

```bash
python -m pip install .
python -m pip install build
python -m build
wheelawaycheck dist/wheelawaycheck-0.1.0-py3-none-any.whl --cases examples/self-test.json --summary
```

![The checker accepts two cases, rejects an incorrect expected exit and matches the diagnostic examples.](assets/demo.svg)

See the [integration receipt](examples/integration-receipt.json) for the original example.

## Integration

Validate every case against console or GUI entries in the target wheel before installation. Create a temporary venv, install the wheel with `--no-index --no-deps`, clear inherited Python and pip settings, then run each entry from a separate working directory. Compare exit codes, requested stream fragments and optional JSON output.

```python
from pathlib import Path
from wheelawaycheck import run
import json

wheel = next(Path("dist").glob("wheelawaycheck-*.whl"))
cases = json.loads(Path("examples/self-test.json").read_text(encoding="utf-8"))
rows = run(wheel, cases)
assert [r["exit"] for r in rows] == [0, 2]
assert all(r["ok"] for r in rows)
```

The [self-test](examples/self-test.json) uses this checkout. The [older cases](examples/cases.json) refer to a separate wheel. Run `python wheelawaycheck.py dist/wheelawaycheck-0.1.0-py3-none-any.whl --cases examples/mismatch.json` to see an intentional mismatch.

For another project use the [composite action](action.yml) after Python setup and the wheel build. Pin a reviewed revision and adjust both input paths.

```yaml
- uses: llwwx/WheelAwayCheck@2d89ace68f8a6a275d1d7fdb1e8dd999521e7832
  with:
    wheel: dist/your_project-0.1.0-py3-none-any.whl
    cases: cases.json
```

After installation, add this step to your workflow.

```yaml
- name: Test the built wheel from a fresh directory
  run: python tools/check_release.py
```

### Smoke-test a command that reads a pipe

The test suite builds a small wheel containing `checked-echo` and runs this case outside the checkout.

```json
[{"argv":["checked-echo"],"stdin":"树\n","exit":0,"stderr_contains":"diagnostic","stdout_json":{"line":"树"}}]
```

Run `python -m unittest discover -s tests -p test_streams.py -v` to reproduce it. A case receives the supplied UTF-8 text or immediate EOF. JSON checks require exactly one value on stdout. They ignore object key order and whitespace but preserve array order and distinguish booleans, integers and floats. Duplicate keys, nonfinite numbers and malformed output fail the case. Cases using the new fields include `mismatches` in the JSON result.

## Data contract

| Field | Contract |
|---|---|
| `wheel` | A local trusted wheel with one entry point metadata file. |
| `argv` | A nonempty string array. The first value names an entry declared by this wheel. |
| `exit, stdout_contains` | Required integer exit status and optional substring of standard output. |
| `stdin, stderr_contains` | Optional input text and required fragment of standard error. |
| `stdout_json` | Optional expected JSON value, including `null`. All supplied assertions must hold. |
| `results` | Each row records `argv`, actual `exit`, Boolean `ok`, `stdout` and `stderr`. |

```json
[
  {
    "argv": [
      "wheelawaycheck",
      "--version"
    ],
    "exit": 0,
    "stdout_contains": "0.1.0"
  },
  {
    "argv": [
      "wheelawaycheck",
      "--invalid-option"
    ],
    "exit": 2
  }
]
```

## CLI reference

| Argument | Behavior |
|---|---|
| `wheel` | Path to a trusted wheel. |
| `--cases FILE` | Required nonempty array of JSON cases. |
| `--summary` | Show passing and total case counts. |
| `--json` | Show every result. This is the default. |
| `--version` | Show the release version. |
| `-h, --help` | List options and usage. |

| Exit | Meaning |
|---|---|
| `0` | Every case met its expectation. |
| `1` | At least one executed case differed. |
| `2` | Bad arguments, invalid metadata, installation or execution failure. |

## Scope and limits

Only run trusted wheels and arguments. The checker executes package code and cannot isolate hostile code. It installs no third-party dependencies. Installation has a 120-second timeout and each case has 30 seconds. Review captured output before sharing logs.

## Development and verification

Use a fresh environment and a clean `dist/` directory. [CI](.github/workflows/ci.yml) covers Python 3.11 and 3.12 on Linux, Windows and macOS.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

The wheel wildcard above uses Bash. In PowerShell pass the full path to the built wheel.

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [GitHub Actions](https://github.com/llwwx/WheelAwayCheck/actions/workflows/ci.yml)

## License

[0BSD](LICENSE)
