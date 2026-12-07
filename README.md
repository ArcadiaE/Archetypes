# LocalAI App

Windows 桌面聊天应用。用户可以在 Hugging Face 搜索 GGUF 模型。下载页根据电脑的可用内存、显存和磁盘空间排列候选版本。应用校验下载文件后，通过 Ollama 在本机运行模型。

仓库提供开发版源码和 Windows x64 测试安装包的构建脚本。容量估算不能保证模型兼容。显存检测目前支持 NVIDIA 显卡。

## Windows 测试安装包

在 Windows x64 电脑上登录有仓库访问权限的 GitHub 账号。打开 [0.1.1 下载页](https://github.com/ArcadiaE/LocalAI-App/releases/tag/v0.1.1)，在 Assets 下选择 `LocalAI-0.1.1-x64.msi`。

双击 MSI 安装后，在开始菜单打开 LocalAI App。安装包包含 Python 和界面运行库。首次部署模型需要联网。若未检测到 Ollama，独立服务模式会下载运行程序。

安装版默认将数据保存在 `%LOCALAPPDATA%\LocalAI-App\Data`。设置与开发版分开保存。要沿用开发版的会话，退出开发版后，在安装版选择原来的下载目录和运行方式。卸载保留数据与设置。

## 构建安装包

先按下节创建开发环境。另需在 PATH 中提供 Windows x64 的 `python3.12.exe`，用于生成 MSI。构建时需联网获取许可文本。

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3 pyinstaller-hooks-contrib==2026.10
.\build.ps1
```

产物位于 `dist`。测试包未签名。对外发布前需完成第三方许可核查和其他电脑上的安装测试。

## 运行开发版

安装 Windows 版 Python 3.13 和 Python 启动器。在项目目录打开 PowerShell，依次执行以下命令。

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\启动App.cmd
```

以后可双击 `启动App.cmd` 打开应用。搜索和下载需要联网。首次部署前可先安装 [Ollama](https://ollama.com/download/windows)。

离线聊天需保留本机运行程序和已部署的模型。打开“已部署模型与会话”，选择模型后即可查看历史和续聊。

## 安装版验收

首次安装和覆盖升级后，可在源码目录执行 `.\verify_install.ps1`。脚本核对安装目录的文件数量及 SHA-256，可发现升级过程中遗漏的运行库。

在未安装 Python 和 Ollama 的 Windows x64 测试机上安装 0.1.1。预留 6 GB 磁盘空间。联网后打开 PowerShell，执行以下命令。

```powershell
$exe = "$env:LOCALAPPDATA\Programs\LocalAI-App\LocalAI.exe"
$test = "$env:LOCALAPPDATA\LocalAI-Acceptance"
if (Test-Path $test) { throw "Test directory already exists" }
(Start-Process $exe --test-deploy -Wait -PassThru).ExitCode
Get-Content "$test\deploy.log" -Encoding UTF8 -Tail 5
```

程序下载指定版本的 Qwen2.5-0.5B 和 Ollama 官方运行包。校验并部署后保存一轮问答。收到退出码 0 和 PASS 后，断开测试机网络。在同一窗口执行以下命令。

```powershell
(Start-Process $exe --test-offline -Wait -PassThru).ExitCode
Get-Content "$test\offline.log" -Encoding UTF8 -Tail 5
```

退出码应为 0，日志末行应含 PASS 和“海豚”。升级后重复离线测试。命令直接调用部署和聊天逻辑，未覆盖在线搜索和鼠标操作。另需打开窗口，选择测试目录，在“已部署模型与会话”中核对记录。卸载后检查数据，再清理测试目录。

## 0.1.1 第三方组件核查

安装目录的 `files.sha256` 列出文件路径和校验值。以下记录适用于本机测试构建。

| 组件 | 随包材料及核查结果 | 对外分发前待办 |
|---|---|---|
| Python 3.13.18、psutil 7.2.2、PyInstaller 6.22.3 | 附许可文本，含 [PyInstaller 打包例外](https://pyinstaller.org/en/stable/license.html)。 | 按 [Python 许可清单](https://docs.python.org/3.13/license.html) 复核静态依赖。 |
| Qt、PySide6、Shiboken6 6.12.1 | 附 LGPLv3 和 GPLv3 文本。Qt 动态库单独存放。 | 按 [Qt 许可要求](https://www.qt.io/development/open-source-lgpl-obligations) 准备对应源码和构建材料，验证库替换。核对[模块和插件的第三方声明](https://doc.qt.io/qt-6/licenses-used-in-qt.html)，包括软件渲染库。 |
| OpenSSL 3.5.9、SQLite 3.53.1、libffi | 附 [Apache 2.0](https://openssl-library.org/source/license/) 文本。[SQLite 官方声明](https://www.sqlite.org/copyright.html)列明其代码属于公有领域。 | 查明 libffi 构建版本并补齐版权声明，核对 OpenSSL 随附声明。 |
| Microsoft C/C++ 运行库和 UCRT | 已定位运行库 DLL。 | 按 [Microsoft 分发规则](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) 核对来源和授权。 |

Ollama 和模型权重在部署时另行下载，适用各自的许可。

## 本地数据

“备份聊天”把当前模型的全部会话和共享的旧会话保存为明文 `.localai` 文件。搜索条件不影响备份范围。文件不含模型和下载任务。请保存在受保护的位置。

恢复时打开同一仓库、修订号和文件版本的模型，选择“恢复聊天”。已有会话按编号整条跳过，不合并缺失的问答。其他模型的普通会话需要分别备份。

聊天侧栏列出当前模型的会话和导入的旧会话。搜索范围包括标题、提问和回复。选中会话后可重命名或删除。删除需确认，无法撤销。导入的会话由各模型共享，删除后原控制台的数据库保持不变。

开发版默认把模型、下载任务和聊天记录保存在项目下的 `Downloads` 目录。恢复下载时，请选回原目录和原运行方式，再打开“未完成任务”。更换电脑前，请退出应用并备份数据目录。
