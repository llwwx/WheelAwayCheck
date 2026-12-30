<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong> · <a href="examples/">示例</a> · <a href="tests/">测试</a></p>

<p align="center"><img src="assets/banner.zh-CN.svg" alt="构建出的 wheel 在全新的临时环境中安装，不安装依赖。" width="960"></p>

<h1 align="center">WheelAwayCheck</h1>

<p align="center"><strong>实测安装后的命令和用户应当看到的报错。</strong></p>

**一分钟自测，需安装 `build`** · 在全新临时环境中核验版本输出。[第二个用例](examples/diagnostics.json) 要求命令退出 `2` 且标准错误中提到 `--cases`，两项都符合才通过。

```bash
python -m build
python wheelawaycheck.py dist/wheelawaycheck-0.1.0-py3-none-any.whl --cases examples/diagnostics.json --summary
```

```text
PASS  matched=2  total=2
```

最后一行是检查结果。只运行可信 wheel。临时环境只安装目标 wheel，不安装其依赖。

<p align="center"><img src="assets/badges.zh-CN.svg" alt="Python 3.11+ · 运行依赖 0 · 版本 0.1.0 · Ruff 0.17.8 · 许可 0BSD" width="531"></p>

[快速开始](#快速开始) · [集成方式](#集成方式) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [适用范围与限制](#适用范围与限制) · [开发与验证](#开发与验证)

## 为什么使用 WheelAwayCheck

用 WheelAwayCheck 检查它自己的 wheel。第一项要求返回版本号，第二项故意传入无效参数并期望退出码 `2`。两次实际退出码都符合约定时，整组检查就通过。

- 命令导入了只存在于源码目录中的模块。
- 打包配置变更后，声明的命令行入口消失。
- 进程以零退出，却没有输出下游脚本要求的文本。

![第二条命令应当退出 2，并在标准错误中提到 --cases。](assets/concept.zh-CN.svg)

## 快速开始

在仓库根目录运行，使用 Python 3.11+ · 仅需标准库。

演示还运行了[故意填错预期值的用例](examples/mismatch.json)。预期值是 `1`，命令实际返回 `0`，因此检查器退出 `1`。

```bash
python -m pip install .
python -m pip install build
python -m build
wheelawaycheck dist/wheelawaycheck-0.1.0-py3-none-any.whl --cases examples/self-test.json --summary
```

![检查器通过两个用例，拒绝错误退出码预期，并通过标准错误诊断用例。](assets/demo.zh-CN.svg)

原始示例见[集成记录](examples/integration-receipt.json)。

## 集成方式

在安装前依据目标 wheel 声明的控制台或 GUI 入口检查全部用例。新建临时环境，使用 `--no-index --no-deps` 安装，清理继承的 Python 与 pip 配置，再在单独工作目录中调用入口。逐项比较退出码、指定的输出片段及可选的 JSON 结果。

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

[自测](examples/self-test.json) 使用本项目的 wheel，[旧版用例](examples/cases.json) 依赖另一个项目的 wheel。可运行 `python wheelawaycheck.py dist/wheelawaycheck-0.1.0-py3-none-any.whl --cases examples/mismatch.json` 查看故意设置的预期偏差。

其他项目可以在配置 Python 并构建 wheel 后使用[组合动作](action.yml)。请固定审阅过的版本并调整两个输入路径。

```yaml
- uses: llwwx/WheelAwayCheck@2d89ace68f8a6a275d1d7fdb1e8dd999521e7832
  with:
    wheel: dist/your_project-0.1.0-py3-none-any.whl
    cases: cases.json
```

安装完成后，可在工作流中加入这一步。

```yaml
- name: Test the built wheel from a fresh directory
  run: python tools/check_release.py
```

### 测试从管道读取输入的命令

测试套件构建一个包含 `checked-echo` 的小型 wheel，并在源码目录外运行以下用例。

```json
[{"argv":["checked-echo"],"stdin":"树\n","exit":0,"stderr_contains":"diagnostic","stdout_json":{"line":"树"}}]
```

运行 `python -m unittest discover -s tests -p test_streams.py -v` 即可复现。用例接收指定的 UTF-8 文本，省略时直接收到输入结束信号。JSON 检查要求标准输出仅有一个值，忽略对象键顺序和格式空白，保留数组顺序，区分布尔、整数与浮点数。重复键、非有限数和格式错误均使该用例失败。使用新字段的用例会在 JSON 结果中列出 `mismatches`。

## 输入与输出

| 字段 | 约束与含义 |
|---|---|
| `wheel` | 可信的本地 wheel，含唯一入口元数据文件。 |
| `argv` | 非空字符串列表，第一项必须是这个 wheel 声明的入口名。 |
| `exit, stdout_contains` | 必填整数退出码，以及可选的标准输出子串。 |
| `stdin, stderr_contains` | 可选的输入文本与标准错误中应包含的片段。 |
| `stdout_json` | 可选的 JSON 预期值，包括 `null`。全部断言均须通过。 |
| `results` | 每项记录 `argv`、实际退出码 `exit`、布尔值 `ok`、`stdout` 和 `stderr`。 |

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

## 命令行参考

| 参数 | 作用 |
|---|---|
| `wheel` | 可信 wheel 的路径。 |
| `--cases FILE` | 必填，JSON 文件中须有非空用例数组。 |
| `--summary` | 显示通过数与总数。 |
| `--json` | 显示每条结果，默认为该格式。 |
| `--version` | 显示版本号。 |
| `-h, --help` | 查看参数和用法。 |

| 退出码 | 含义 |
|---|---|
| `0` | 全部符合预期。 |
| `1` | 至少一项执行结果不符合预期。 |
| `2` | 参数或元数据错误，或安装及执行失败。 |

## 适用范围与限制

仅使用可信 wheel 和参数。检查器会执行软件包代码，无法隔离恶意代码。不会安装第三方依赖。安装限时 120 秒，每个用例限时 30 秒，分享前请检查日志内容。

## 开发与验证

请在独立环境中运行，并确保 `dist/` 为空。[CI](.github/workflows/ci.yml) 覆盖 Linux、Windows 和 macOS 上的 Python 3.11、3.12。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

上面的 wheel 通配符适用于 Bash。在 PowerShell 中请填写生成的 wheel 文件完整路径。

[贡献说明](CONTRIBUTING.md) · [变更记录](CHANGELOG.md) · [GitHub Actions](https://github.com/llwwx/WheelAwayCheck/actions/workflows/ci.yml)

## 许可证

[0BSD](LICENSE)
