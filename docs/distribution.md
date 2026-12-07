## 第三方组件核查

安装目录的 `files.sha256` 列出文件路径和校验值。以下记录适用于 Windows 测试构建。EXE 安装向导内含应用和运行库。

| 组件 | 随包材料及核查结果 | 对外分发前待办 |
|---|---|---|
| Python 3.13.18、psutil 7.2.2、PyInstaller 6.22.3 | 附许可文本，含 [PyInstaller 打包例外](https://pyinstaller.org/en/stable/license.html)。 | 按 [Python 许可清单](https://docs.python.org/3.13/license.html) 复核静态依赖。 |
| Qt、PySide6、Shiboken6 6.12.1 | 附 LGPLv3 和 GPLv3 文本。Qt 动态库单独存放。 | 按 [Qt 许可要求](https://www.qt.io/development/open-source-lgpl-obligations) 准备对应源码和构建材料，验证库替换。核对[模块和插件的第三方声明](https://doc.qt.io/qt-6/licenses-used-in-qt.html)，包括软件渲染库。 |
| OpenSSL 3.5.9、SQLite 3.53.1、libffi | 附 [Apache 2.0](https://openssl-library.org/source/license/) 文本。[SQLite 官方声明](https://www.sqlite.org/copyright.html)列明其代码属于公有领域。 | 查明 libffi 构建版本并补齐版权声明，核对 OpenSSL 随附声明。 |
| Microsoft C/C++ 运行库和 UCRT | 已定位运行库 DLL。 | 按 [Microsoft 分发规则](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) 核对来源和授权。 |

Ollama 和模型权重在部署时另行下载，适用各自的许可。
