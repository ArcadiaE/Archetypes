## 第三方组件核查

安装目录的 `files.sha256` 列出文件路径和校验值。以下记录适用于 Windows 测试构建。EXE 安装向导内含应用和运行库。

| 组件 | 随包材料及核查结果 | 对外分发前待办 |
|---|---|---|
| Python 3.13.18、psutil 7.2.2、PyInstaller 6.22.3 | 附许可文本，含 [PyInstaller 打包例外](https://pyinstaller.org/en/stable/license.html)。 | 按 [Python 许可清单](https://docs.python.org/3.13/license.html) 复核静态依赖。 |
| Qt、PySide6、Shiboken6 6.12.1 | 附 LGPLv3 和 GPLv3 文本。Qt 动态库单独存放。 | 按 [Qt 许可要求](https://www.qt.io/development/open-source-lgpl-obligations) 准备对应源码和构建材料，验证库替换。核对[模块和插件的第三方声明](https://doc.qt.io/qt-6/licenses-used-in-qt.html)，包括软件渲染库。 |
| OpenSSL 3.5.9、SQLite 3.53.1、libffi | 附 [Apache 2.0](https://openssl-library.org/source/license/) 文本。[SQLite 官方声明](https://www.sqlite.org/copyright.html)列明其代码属于公有领域。 | 查明 libffi 构建版本并补齐版权声明，核对 OpenSSL 随附声明。 |
| Microsoft C/C++ 运行库和 UCRT | 已定位运行库 DLL。 | 按 [Microsoft 分发规则](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) 核对来源和授权。 |

Ollama 和模型权重在部署时另行下载，适用各自的许可。应用新下载的运行时固定为 [Ollama v0.40.21](https://github.com/ollama/ollama/releases/tag/v0.40.21)，Windows x64 ZIP 的发布方 SHA-256 为 `fa72024c5efea1161a595d09838e045f2a100feb8ab0c01f4d5b3c9d92c64130`。应用同时核对该固定摘要和实际下载文件，已有运行时不会被自动替换。已在隔离数据目录完成该版本的部署、完整回复、停止请求、删除下载、删除部署、重新部署及进程回收验证；干净 Windows 安装和其他运行时环境仍需分别核查。

项目构建版本集中在 `packaging/VERSION`。GitHub Actions 的 Windows 工作流只负责编译、打包、文件版本和哈希校验，不替代本表的分发核查、真实安装测试或签名。
