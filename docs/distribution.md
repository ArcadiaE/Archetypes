## 第三方组件与许可

应用代码使用 [MIT](../LICENSE)。安装目录中的 `files.sha256` 列出随包文件及其校验值。`NOTICES.txt` 说明第三方组件。

| 组件 | 随包文本及上游来源 |
|---|---|
| Python、psutil、PyInstaller | 见 Python.txt、psutil.txt、PyInstaller.txt，以及 [Python 许可清单](https://docs.python.org/3.13/license.html)和 [PyInstaller 打包例外](https://pyinstaller.org/en/stable/license.html)。 |
| Qt、PySide6、Shiboken6 | 动态库随附 LGPLv3 和 GPLv3 文本。见 [Qt 许可与库替换说明](https://www.qt.io/development/open-source-lgpl-obligations)及[模块和插件声明](https://doc.qt.io/qt-6/licenses-used-in-qt.html)。 |
| OpenSSL、SQLite、libffi | OpenSSL 附 [Apache 2.0](https://openssl-library.org/source/license/) 文本。SQLite 提供[公有领域声明](https://www.sqlite.org/copyright.html)。现有清单未记录 libffi 的构建版本。 |
| Microsoft C/C++ 运行库和 UCRT | 见 [Microsoft 运行库分发说明](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)。 |

Ollama 和模型权重单独下载，各自适用发布者的许可。新下载的运行时固定为 [Ollama v0.40.21](https://github.com/ollama/ollama/releases/tag/v0.40.21)。Windows x64 ZIP 的发布方 SHA-256 为 `fa72024c5efea1161a595d09838e045f2a100feb8ab0c01f4d5b3c9d92c64130`。
