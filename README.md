# WheelAwayCheck

[![CI](https://github.com/llwwx/WheelAwayCheck/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/llwwx/WheelAwayCheck/actions/workflows/ci.yml)

> Test a built wheel in a fresh venv and foreign working directory.

![Actual verification receipt](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Tests](tests/) · [License](LICENSE)

## Install

Python 3.11+.

```sh
python -m pip install .
```

## Use

Build your wheel first, then run `wheelawaycheck dist/project.whl --cases cases.json`. Cases are a JSON array of objects with argv (string list, declared entry point name first), exit integer, stdout_contains optional text:

```json
[
  {"argv": ["your-command", "--help"], "exit": 0, "stdout_contains": "usage:"}
]
```

The command must be declared in the target wheel's console_scripts or gui_scripts. A fresh virtual environment's unrelated Python/pip command is not proof of your wheel's installability. All cases are validated before installation. Composite action action.yml exposes wheel and cases inputs; use it from a checkout after setup-python. No dependencies are downloaded. The checker removes inherited Python and pip settings that could contaminate the test environment. It intentionally installs with no dependencies; wheels requiring additional packages should use an explicit dependency-aware integration workflow.

## Scope and limits

Trusted wheel and trusted test argv only: installing and running package code is intentional. Entry executable must resolve from venv bin/Scripts, not arbitrary host path; subprocesses have timeout. Not a sandbox for untrusted code.

## Verification

```sh
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```



License: 0BSD.

See [actual local integration receipt](examples/integration-receipt.json).
