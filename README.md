# LocalAI App

Windows 桌面聊天应用。用户可以在 Hugging Face 搜索 GGUF 模型。下载页根据电脑的可用内存、显存和磁盘空间排列候选版本。应用校验下载文件后，通过 Ollama 在本机运行模型。

当前提供开发版源码，尚无 Windows 安装包。容量估算不能保证模型兼容。显存检测目前支持 NVIDIA 显卡。

## 运行开发版

安装 Windows 版 Python 3.13，保留 Python 启动器和 Tcl/Tk 组件。在项目目录打开 PowerShell，依次执行以下命令。

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\启动App.cmd
```

以后可双击 `启动App.cmd` 打开应用。搜索和下载需要联网。首次部署前可先安装 [Ollama](https://ollama.com/download/windows)。

## 本地数据

聊天侧栏列出当前模型的会话和导入的旧会话。搜索范围包括标题、提问和回复。选中会话后可重命名或删除。删除需确认，无法撤销。导入的会话由各模型共享，删除后原控制台的数据库保持不变。

应用默认把模型、下载任务和聊天记录保存在项目下的 `Downloads` 目录。恢复下载时，请选回原目录和原运行方式，再打开“未完成任务”。更换电脑前，请退出应用并备份数据目录。
