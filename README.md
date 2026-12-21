<h1 align="center">WheelAwayCheck</h1>

<p align="center"><strong>A wheel isn't ready until its installed commands work.</strong></p>

<p align="center">
  <a href="https://github.com/llwwx/WheelAwayCheck/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/llwwx/WheelAwayCheck/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB">
  <a href="LICENSE"><img alt="License: 0BSD" src="https://img.shields.io/badge/License-0BSD-27A07D"></a>
</p>

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="examples/">Examples</a> · <a href="tests/">Tests</a></p>

<p align="center"><img src="assets/demo.svg" alt="Actual local verification results" width="850"></p>

## Install

Requires Python 3.11+. Install from source:

```bash
git clone https://github.com/llwwx/WheelAwayCheck.git
cd WheelAwayCheck
python -m pip install .
```

## Why test away from the checkout?

A command that works beside the source tree can still fail after release: undeclared entry points, missing packaged code and accidental local imports may go unnoticed. WheelAwayCheck installs a **built wheel** into a fresh virtual environment, then invokes its declared commands from a foreign working directory.

| Check | Evidence |
| --- | --- |
| Target wheel install | Offline, no dependencies installed |
| Declared commands | Only console/gui entry points belonging to the wheel |
| Real subprocess | Exit code, stdout and stderr captured |
| Clean environment | Removes inherited Python/pip settings that could mask packaging errors |

## Quick start

Try the checker against its own wheel. After installing from source above, build the wheel:

```bash
python -m pip install build
python -m build
```

Save this JSON as `cases.json`:

```json
[
  {"argv": ["wheelawaycheck", "--help"], "exit": 0, "stdout_contains": "--cases"},
  {"argv": ["wheelawaycheck", "--invalid-option"], "exit": 2}
]
```

Run the checker (use the actual wheel name in `dist/` if the project version changes):

```bash
wheelawaycheck dist/wheelawaycheck-0.1.0-py3-none-any.whl --cases cases.json
```

The JSON report includes these fields for each executed case (abridged output):

```json
[
  {"argv": ["wheelawaycheck", "--help"], "exit": 0, "ok": true},
  {"argv": ["wheelawaycheck", "--invalid-option"], "exit": 2, "ok": true}
]
```

Both cases pass because the actual exits match the expected values. The unabridged output also contains `stdout` and `stderr`.

## For your own package

Build your wheel, then create a JSON array of cases:

| Field | Required | Meaning |
| --- | --- | --- |
| `argv` | Yes | List of strings; first item is a console/gui entry declared by the wheel |
| `exit` | Yes | Expected integer exit code |
| `stdout_contains` | No | String required to occur in stdout |

All cases are validated before installation. Invoking Python or pip already present in the virtual environment is not considered evidence of your target wheel's successful installation.

### GitHub Actions

The [composite action](action.yml) invokes the checker from your own workflow after Python setup and wheel building. Replace the example wheel path and reviewed commit with your built filename and a reviewed, immutable WheelAwayCheck commit:

```yaml
- uses: llwwx/WheelAwayCheck@2d89ace68f8a6a275d1d7fdb1e8dd999521e7832
  with:
    wheel: dist/your_project-0.1.0-py3-none-any.whl
    cases: cases.json
```

If using a checkout of the source instead, run `python wheelawaycheck.py <wheel> --cases cases.json`. Pin action revisions before use.

## Exit codes and limitations

| Exit | Meaning |
| --- | --- |
| 0 | Every case meets its expected result |
| 1 | At least one executed case fails its expectation |
| 2 | Invalid input, missing entry point, install or execution error |

The target wheel is installed with `--no-index --no-deps`; dependencies are intentionally not downloaded. Packages that need third-party runtime dependencies require an explicit dependency-aware integration workflow. Each executable must resolve within the fresh environment's bin/Scripts directory, with subprocess time limits. Use only trusted wheels and arguments: package code really executes, so this is not a sandbox for untrusted code.

The [real prior-project wheel cases](examples/cases.json) and [integration receipt](examples/integration-receipt.json) are retained as historical verification examples, not installable artifacts bundled with this repo.

## Development and verification

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

[GitHub Actions](https://github.com/llwwx/WheelAwayCheck/actions/workflows/ci.yml) checks builds and tests on Linux, Windows, and macOS. See [Contributing](CONTRIBUTING.md), [Changelog](CHANGELOG.md), and the [0BSD license](LICENSE).

Issues with reproducible counterexamples are welcome; please do not share private datasets, keys, or sensitive artifacts.
