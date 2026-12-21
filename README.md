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

Build your wheel first, then run `wheelawaycheck dist/project.whl --cases cases.json`. Cases are JSON objects with argv list (entry point name first), exit integer, stdout_contains optional text. Composite action action.yml exposes wheel and cases inputs; use it from a checkout after setup-python. No dependencies are downloaded.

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
