# LocalAI App

Windows 桌面聊天应用。用户可以在 Hugging Face 搜索 GGUF 模型。下载页根据电脑的可用内存、显存和磁盘空间排列候选版本。应用校验下载文件后，通过 Ollama 在本机运行模型。

仓库提供开发版源码和 Windows x64 测试安装包的构建脚本。容量估算不能保证模型兼容。显存检测目前支持 NVIDIA 显卡。

## Windows 测试安装包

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

安装 Windows 版 Python 3.13，保留 Python 启动器和 Tcl/Tk 组件。在项目目录打开 PowerShell，依次执行以下命令。

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\启动App.cmd
```

以后可双击 `启动App.cmd` 打开应用。搜索和下载需要联网。首次部署前可先安装 [Ollama](https://ollama.com/download/windows)。

离线聊天需保留本机运行程序和已部署的模型。打开“已部署模型与会话”，选择模型后即可查看历史和续聊。

## 本地数据

“备份聊天”把当前模型的全部会话和共享的旧会话保存为明文 `.localai` 文件。搜索条件不影响备份范围。文件不含模型和下载任务。请保存在受保护的位置。

恢复时打开同一仓库、修订号和文件版本的模型，选择“恢复聊天”。已有会话按编号整条跳过，不合并缺失的问答。其他模型的普通会话需要分别备份。

聊天侧栏列出当前模型的会话和导入的旧会话。搜索范围包括标题、提问和回复。选中会话后可重命名或删除。删除需确认，无法撤销。导入的会话由各模型共享，删除后原控制台的数据库保持不变。

开发版默认把模型、下载任务和聊天记录保存在项目下的 `Downloads` 目录。恢复下载时，请选回原目录和原运行方式，再打开“未完成任务”。更换电脑前，请退出应用并备份数据目录。
