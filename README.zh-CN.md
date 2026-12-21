<h1 align="center">WheelAwayCheck</h1>

<p align="center"><strong>离开源码目录，验证 wheel 的真实安装入口。</strong></p>

<p align="center">
  <a href="https://github.com/llwwx/WheelAwayCheck/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/llwwx/WheelAwayCheck/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB">
  <a href="LICENSE"><img alt="License: 0BSD" src="https://img.shields.io/badge/License-0BSD-27A07D"></a>
</p>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong> · <a href="examples/">示例</a> · <a href="tests/">测试</a></p>

<p align="center"><img src="assets/demo.svg" alt="真实本地验证结果" width="850"></p>

## 安装

需要 Python 3.11+；从源码安装：

```bash
git clone https://github.com/llwwx/WheelAwayCheck.git
cd WheelAwayCheck
python -m pip install .
```

## 为什么必须脱离源码目录测试？

程序在源码目录旁运行正常，不代表打包后同样可用。入口点遗漏、模块未打入 wheel、意外从源码目录导入等问题往往直到发布才出现。WheelAwayCheck 将**构建后的 wheel** 安装到全新的虚拟环境，再切换至无关目录运行其声明的命令。

| 验证项 | 证据 |
| --- | --- |
| wheel 安装 | 离线安装，不安装额外依赖 |
| 正确入口 | 仅允许目标 wheel 声明的 console/gui 入口 |
| 真实进程 | 记录退出码、标准输出和标准错误 |
| 环境隔离 | 清理可能掩盖打包错误的 Python/pip 环境设置 |

## 快速开始

源码安装后，可以先用工具检验它自己的 wheel：

```bash
python -m pip install build
python -m build
```

将以下 JSON 保存为 `cases.json`：

```json
[
  {"argv": ["wheelawaycheck", "--help"], "exit": 0, "stdout_contains": "--cases"},
  {"argv": ["wheelawaycheck", "--invalid-option"], "exit": 2}
]
```

执行检查。若项目版本变化，请使用 `dist/` 中的实际 wheel 文件名：

```bash
wheelawaycheck dist/wheelawaycheck-0.1.0-py3-none-any.whl --cases cases.json
```

每项检查输出如下字段（节选）：

```json
[
  {"argv": ["wheelawaycheck", "--help"], "exit": 0, "ok": true},
  {"argv": ["wheelawaycheck", "--invalid-option"], "exit": 2, "ok": true}
]
```

两项均通过，因为实际退出码均符合预期。完整输出另外包含 `stdout` 与 `stderr`。

## 接入你的 Python 项目

构建项目 wheel，再编写 JSON 数组形式的测试用例：

| 字段 | 是否必需 | 含义 |
| --- | --- | --- |
| `argv` | 是 | 字符串列表，第一项为该 wheel 声明的 console/gui 命令 |
| `exit` | 是 | 预期整数退出码 |
| `stdout_contains` | 否 | 标准输出应包含的文本 |

安装前先校验全部用例。不会把虚拟环境自带的 Python 或 pip 当成目标 wheel 入口正确的证据。

### GitHub Actions 集成

在工作流中完成 Python 配置和 wheel 构建后，可使用该项目的[复合 Action](action.yml)。将示例文件名替换为实际 wheel，并将提交号改为经过核验的固定 commit SHA：

```yaml
- uses: llwwx/WheelAwayCheck@2d89ace68f8a6a275d1d7fdb1e8dd999521e7832
  with:
    wheel: dist/your_project-0.1.0-py3-none-any.whl
    cases: cases.json
```

也可以检出工具源码后，运行 `python wheelawaycheck.py <wheel> --cases cases.json`。建议始终固定所用 Action 版本。

## 退出码与适用边界

| 退出码 | 含义 |
| --- | --- |
| 0 | 所有用例均符合预期 |
| 1 | 至少一个真实执行用例与预期不同 |
| 2 | 输入无效、入口不存在、安装或执行错误 |

工具使用 `--no-index --no-deps` 安装目标 wheel，有意不下载依赖。依赖额外第三方库的项目应另建能管理依赖的集成测试流程。可执行文件必须来自新环境的 bin/Scripts 目录，并设有子进程超时。可信 wheel 和可信参数是使用前提，因为真实包代码会被执行；它不是不可信代码沙箱。

[前序真实项目 wheel 的测试用例](examples/cases.json)和[集成验证记录](examples/integration-receipt.json)用于展示历史验证结果，该 wheel 未随本仓库分发。

## 开发与验证

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

[GitHub Actions](https://github.com/llwwx/WheelAwayCheck/actions/workflows/ci.yml) 验证 Linux、Windows、macOS 上的构建与测试。查看[贡献指南](CONTRIBUTING.md)、[更新记录](CHANGELOG.md)及[开源许可证](LICENSE)。

欢迎提交可独立复现的缺陷与最小测试样例；请勿附带私有数据、密钥或敏感工件。
