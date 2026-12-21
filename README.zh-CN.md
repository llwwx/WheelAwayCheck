# WheelAwayCheck · GitHub Actions 安装后入口检查

![实际验证结果](assets/demo.svg)

GitHub Actions 安装后入口检查。Python 3.11+，先在仓库目录执行 `python -m pip install .`。接入和运行方式见[英文完整说明](README.md)。附带测试、源码和 0BSD 许可证。

运行 `wheelawaycheck dist/project.whl --cases cases.json`。每个测试项由 argv（wheel 声明的命令名与参数）、exit（预期退出码）、可选 stdout_contains（标准输出片段）组成。不会把虚拟环境自带的 python/pip 当作目标 wheel 的安装成功证据。
