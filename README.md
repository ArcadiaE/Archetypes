<a id="chinese"></a>

<p align="center">
  <img src="docs/assets/archetypes.svg" width="100%" alt="洛维 Archetypes，极轨划过月面，群山倒映在静海中">
</p>

<h1 align="center">洛维 · Archetypes</h1>

<p align="center"><strong>Windows 本地 AI 模型库</strong></p>

<p align="center">
  <a href="#zh-install"><img src="https://img.shields.io/badge/Windows-x64-3973C5" alt="Windows x64"></a>
  <a href="https://github.com/ArcadiaE/Archetypes/releases/latest"><img src="https://img.shields.io/github/v/release/ArcadiaE/Archetypes?label=Release&amp;color=5656AB" alt="最新发布版本"></a>
  <a href="docs/development.md#run-from-source"><img src="https://img.shields.io/badge/Python-3.13-3776AB?logo=python&amp;logoColor=white" alt="Python 3.13"></a>
  <a href="#zh-chat"><img src="https://img.shields.io/badge/Ollama-Local-6E56CF" alt="Ollama 本地推理"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-2E8540" alt="MIT 许可证"></a>
</p>

<p align="center">
  <strong><a href="https://github.com/ArcadiaE/Archetypes/releases/download/v1.1.0/Archetypes-Setup-1.1.0-x64.exe">下载洛维 v1.1.0</a></strong>
  · <a href="https://github.com/ArcadiaE/Archetypes/releases/tag/v1.1.0">发布说明</a>
  · <a href="#english" lang="en">English</a>
</p>

## 项目简介

用洛维，你可以在 Windows 电脑上下载、部署和运行 AI 模型。洛维根据可用内存、显存和磁盘空间估算适合的版本。兼容聊天模型部署后可以离线对话，聊天记录保存在本机。

v1.1.0 适用于 Windows x64。安装包未签名，Windows 或浏览器可能显示安全提示。[安装安全提示](docs/windows-download.md#zh-cn)

[SHA-256 校验文件](https://github.com/ArcadiaE/Archetypes/releases/download/v1.1.0/SHA256SUMS.txt) · [回退版 v1.0.0](https://github.com/ArcadiaE/Archetypes/releases/tag/v1.0.0) · [全部版本](https://github.com/ArcadiaE/Archetypes/releases)

[安装](#zh-install) · [找模型](#zh-library) · [部署与聊天](#zh-chat) · [管理模型](#zh-manage) · [备份与隐私](#zh-backup) · [常见问题](#zh-faq)

## 洛维能做什么

| 功能 | 使用方法 |
| --- | --- |
| 挑选模型 | 搜索名称，或按类型和厂商筛选。预计适合本机的版本排在前面。 |
| 本地聊天 | 部署兼容的 GGUF 聊天模型；生成回复时可以停止本次请求。 |
| 管理模型 | 分别删除下载文件或已部署模型，聊天记录会保留。 |
| 查找历史对话 | 在“已部署模型与会话”中按标题或消息内容搜索。 |
| 下载图片和视频模型 | 下载文件供兼容的生成工具使用；洛维本身不生成图片或视频。 |

### 联网与离线使用

启动应用时，洛维会访问 Hugging Face 加载模型列表。搜索、查看在线文件信息和下载模型需要联网。本机缺少 Ollama 时，首次部署可能需要从 GitHub 下载运行时；新下载的运行时固定为经过发布信息核对的 Ollama v0.40.21，已有运行时不会被自动替换。

模型和运行环境准备好后，可以通过本机 Ollama 离线聊天。使用已有 Ollama 服务时，请检查该服务的配置。

应用启动时最多每 24 小时向 GitHub 查询一次正式版本。点击“打开下载页”可在浏览器查看新版。模型搜索失败时，点击“查看错误详情”可以复制原因。

项目代码采用 [MIT 许可证](LICENSE)。随包组件见[第三方声明](docs/distribution.md)。每个模型适用其发布者提供的许可证。下载、使用或分发前，请查看对应模型仓库的许可说明。

![模型库界面，左侧显示本机配置，右侧可按类型和发布者筛选](docs/assets/library-zh-CN.png)

<a id="zh-install"></a>

## 安装与存储

1. 下载 `Archetypes-Setup-1.1.0-x64.exe`。遇到浏览器或 SmartScreen 提示时，先查看[双语安装安全教程](docs/windows-download.md#zh-cn)。
2. 双击安装包，选择磁盘或父目录，确认“最终安装位置”后点击“安装”。已有安装可选原目录升级。完成后可从 Windows 开始菜单打开 Archetypes。
3. 打开洛维，在左侧“模型存储位置”下点击“选择目录”。程序和模型可以分盘存放。

默认数据目录为 `%LOCALAPPDATA%\Archetypes\Data`。切换目录后，洛维会显示所选目录中的模型和会话。

<details>
<summary>校验安装包的 SHA-256</summary>

将安装包和 `SHA256SUMS.txt` 下载到同一目录，在该目录打开 PowerShell 并运行：

```powershell
$file = 'Archetypes-Setup-1.1.0-x64.exe'
$actual = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
$pattern = '^([0-9a-fA-F]{64})  ' + [regex]::Escape($file) + '$'
$rows = @(Get-Content -LiteralPath .\SHA256SUMS.txt |
    Where-Object { $_ -match $pattern })
if ($rows.Count -ne 1 -or $actual -ne $rows[0].Substring(0,64)) {
    throw 'SHA-256 verification failed'
}
'SHA-256 OK'
```

校验失败时，请停止安装并重新下载。SHA-256 用于核对文件是否与发布页提供的副本一致；发布者身份需要通过代码签名验证。

</details>

<details>
<summary>查看安装向导</summary>

<img src="docs/assets/setup-zh-CN.png" width="560" alt="安装向导里的程序安装位置和浏览按钮">

</details>

<a id="zh-library"></a>

## 找模型并下载

在“浏览模型”中输入名称即可搜索 Hugging Face，也可以组合类型和厂商筛选。点击“加载更多”查看下一页。搜索结果列出文件大小，左侧显示当前磁盘剩余空间。点击“下载模型文件”后，洛维会校验文件完整性。

对于文件名能够明确区分为同一模型不同精度或检查点的根目录 Safetensors 权重，洛维会分别列出，避免一次下载全部版本。分片、多组件或依赖关系不明确的仓库仍作为完整文件包下载。

在“我的下载”中查看已保存版本。在左侧“已下载的模型文件”中选择版本可打开所在文件夹；下载中断后，可在“未完成任务”中继续。

<details>
<summary>查看千问图片模型的筛选结果</summary>

![图片类型和千问发布者筛选下的结果](docs/assets/image-zh-CN.png)

</details>

### 怎么看设备提示

设备提示根据模型文件大小和当前可用资源估算，不是加载成功的保证。上下文长度、运行时、模型结构和其他程序的资源占用都会影响实际需求。没有检测到 NVIDIA 显卡时，会使用系统内存估算 CPU 运行所需空间。

| 提示 | 怎么选 |
| --- | --- |
| **推荐 GPU** | 所选 NVIDIA 显卡的可用显存预计够用，可以先用短对话测试。 |
| **CPU 可试** | 按目前可用内存估算，可以尝试在 CPU 上运行。 |
| **内存紧张** | 仍可下载和部署，但模型可能在生成回复时无法加载。 |
| **磁盘紧张** | 下载和部署都会占用空间，可更换存储目录或清理磁盘。 |

<a id="zh-chat"></a>

## 部署与聊天

以千问为例，搜索 `Qwen2.5-0.5B-Instruct-GGUF`，选择文件名含 `Q4_K_M` 的版本。文件约 469 MiB，部署还需要额外磁盘空间。

1. 下载完成后打开“我的下载”，选中版本并点击“部署模型”。
2. 部署完成后点击“开始聊天”。下次可从左侧“已部署模型与会话”继续。
3. 生成回复时，点击“停止生成”可停止本次请求。输入内容会保留，不完整回复不会写入聊天数据库。停止请求的实际完成时间取决于本地 Ollama 和模型后端。

聊天窗口底部的“上下文长度”默认为 4096 词元。下拉选项会根据模型大小和当前可用内存给出几个可试长度，也可以自行输入其他数值并自动保存。未列为可试的数值仍然可以选择；较长的上下文需要更多内存，也可能超过模型本身支持的上限。

如果电脑上已经运行 Ollama，可在左侧“Ollama 服务”中选择“已有服务 · 11434”。

![我的下载页面，选中已下载的聊天模型后可以部署](docs/assets/downloads-zh-CN.png)

<details>
<summary>查看聊天和历史会话</summary>

![聊天窗口和历史会话侧栏](docs/assets/chat-zh-CN.png)

</details>

<a id="zh-manage"></a>

## 管理模型与磁盘空间

在“我的下载”中选中版本，打开“管理”：

- **删除下载文件**：只删除此版本的本地下载文件。有效部署和聊天记录保留，以后可以重新下载。
- **删除已部署模型**：从当前选择的 Ollama 服务删除部署。下载文件和聊天记录保留，重新部署后仍可找到原会话。共享模型数据可能仍占用磁盘空间。

删除部署需要连接对应的 Ollama 服务，不会为了删除而自动下载运行时。使用已有服务时，其他应用也可能受到模型删除影响。洛维不会直接删除 Ollama 的共享 blob 或用户自己的 `.ollama` 目录。

<a id="zh-backup"></a>

## 备份、迁移与隐私

聊天记录保存在所选数据目录中**未加密的** `ModIsle.sqlite3` 数据库中，旧数据目录可能使用 `LocalAI.sqlite3`。`.archetypes` 聊天备份也可以直接读取。请将数据目录和备份保存在私人位置，分享前检查是否包含敏感信息。

1. 在原电脑打开模型的聊天窗口，点击“备份聊天”，用一个新文件名保存 `.archetypes` 文件。
2. 在新电脑部署同一仓库、同一修订和同一文件版本的模型。
3. 点击“恢复聊天”并选择备份；已有会话会跳过。

<a id="zh-faq"></a>

## 常见问题

### 为什么找不到以前下载的模型？

检查左侧“模型存储位置”。如果更换过目录，切回下载时使用的文件夹。只删除下载文件不会删除有效部署；可以在“我的下载”中重新下载。

### 磁盘或内存不足怎么办？

可在“管理”中分别清理下载文件或部署。内存紧张时，关闭占用内存的程序或选择更小的版本。

### 为什么有的条目无法下载？

有些仓库需要发布者授权，有些文件缺少完整性校验信息。选中版本后可以查看原因。

### 如何切换语言或使用旧版数据？

在主窗口左侧选择“简体中文”或“English”。洛维可以读取旧版 LocalAI 的数据目录和聊天备份。

### 遇到问题如何反馈？

请在 [GitHub Issues](https://github.com/ArcadiaE/Archetypes/issues) 提供应用版本、Windows 版本、模型名称、复现步骤和错误提示。使用 App 独立服务时，可在模型存储目录查看 `Ollama.log`。请只附相关日志片段，并先移除用户名、私人路径和敏感内容。

## English

<img align="right" width="88" height="88" src="docs/assets/luowei-mark.svg" alt="Archetypes">

Archetypes lets you run AI on a Windows PC. It estimates suitable models from available RAM, graphics memory and disk space. Compatible chat models work offline after deployment, and conversations stay on your computer.

Archetypes v1.1.0 is available for Windows x64. The installer is unsigned. Windows or your browser may display a security warning.

**[Download Archetypes v1.1.0](https://github.com/ArcadiaE/Archetypes/releases/download/v1.1.0/Archetypes-Setup-1.1.0-x64.exe)** · [Release notes](https://github.com/ArcadiaE/Archetypes/releases/tag/v1.1.0) · [简体中文](#chinese)

[Installer security guide](docs/windows-download.md#english) · [SHA-256 checksum](https://github.com/ArcadiaE/Archetypes/releases/download/v1.1.0/SHA256SUMS.txt) · [Fallback v1.0.0](https://github.com/ArcadiaE/Archetypes/releases/tag/v1.0.0) · [All releases](https://github.com/ArcadiaE/Archetypes/releases)

[Install](#en-install) · [Find models](#en-library) · [Deploy and chat](#en-chat) · [Manage models](#en-manage) · [Backups and privacy](#en-backup) · [FAQ](#en-faq)

### What you can do

| Task | Where to start |
| --- | --- |
| Choose a model | Search by name or filter by type and publisher. Versions likely to fit your PC appear first. |
| Chat locally | Deploy a compatible GGUF model and stop an in-progress request when needed. |
| Manage models | Delete downloaded files and deployed models separately without deleting chat history. |
| Resume a conversation | Search Installed models and chats by title or message text. |
| Download image and video models | Save files for a compatible generation tool. Archetypes does not generate images or videos itself. |

#### Online and offline use

Archetypes contacts Hugging Face at startup to load the model library. Searching, retrieving file details and downloading models require internet access. If no local Ollama runtime is available, the first deployment may download one from GitHub. New downloads use Ollama v0.40.21 with a pinned checksum; existing runtimes are not replaced automatically.

Once the model and runtime are ready, you can chat offline through local Ollama. Check the configuration of an existing Ollama service before using it.

At startup, Archetypes checks GitHub for a release at most once every 24 hours. Select **Open download page** to view the release in your browser. If model search fails, select **View error details** to copy the cause.

Archetypes uses the [MIT License](LICENSE). See the [third-party notices](docs/distribution.md) for bundled components. Each model has its own license. Review the publisher's terms before downloading, using or redistributing it.

![Model library showing hardware details, type and publisher filters, and search results](docs/assets/library-en.png)

<a id="en-install"></a>

### Install and choose storage

1. Download `Archetypes-Setup-1.1.0-x64.exe`. If your browser or SmartScreen displays a warning, read the [illustrated security guide](docs/windows-download.md#english).
2. Choose a drive or parent folder. Confirm the final installation folder and click **Install**. Select an existing installation to upgrade in place. Open Archetypes from the installer or Start menu.
3. Click **Choose folder** under **Model storage** to keep models and chats on another drive.

The default data folder is `%LOCALAPPDATA%\Archetypes\Data`. Switching folders opens the library and chats at that location.

<details>
<summary>Verify the installer checksum</summary>

Save the installer and `SHA256SUMS.txt` in the same folder. Open PowerShell there and run:

```powershell
$file = 'Archetypes-Setup-1.1.0-x64.exe'
$actual = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash
$pattern = '^([0-9a-fA-F]{64})  ' + [regex]::Escape($file) + '$'
$rows = @(Get-Content -LiteralPath .\SHA256SUMS.txt |
    Where-Object { $_ -match $pattern })
if ($rows.Count -ne 1 -or $actual -ne $rows[0].Substring(0,64)) {
    throw 'SHA-256 verification failed'
}
'SHA-256 OK'
```

If verification fails, stop and download the files again. The checksum confirms that the file matches the published copy; publisher identity requires a code signature.

</details>

<details>
<summary>View the installer</summary>

<img src="docs/assets/setup-en.png" width="560" alt="Installer with an editable path and a Browse button">

</details>

<a id="en-library"></a>

### Find and download models

Search Hugging Face by name in **Explore models**, or combine type and publisher filters. Select a version and click **Download files** to verify and save it.

Root-level Safetensors checkpoints with clearly distinguishable precision or checkpoint names are listed separately. Sharded, multi-component or ambiguous repositories remain complete packages so required files are not separated.

Open **My downloads** to review saved versions. Use **Downloaded model files** to open a folder, or **Unfinished downloads** to resume an interrupted task.

<details>
<summary>View the Qwen image search</summary>

![Image model results filtered to Qwen](docs/assets/image-en.png)

</details>

#### Read the hardware estimates

Estimates use file size and currently available resources; they do not guarantee that a model will load. Context length, runtime, architecture and other applications can change memory requirements. Without a detected NVIDIA GPU, Archetypes estimates CPU use from system memory.

| Estimate | How to use it |
| --- | --- |
| **GPU recommended** | Free memory on the selected NVIDIA GPU appears sufficient for a short test conversation. |
| **Try on CPU** | Available system memory appears sufficient to try CPU inference. |
| **Low memory** | Download and deployment remain available, but the model may fail to load during a reply. |
| **Low disk space** | Choose another storage folder or free space before downloading and deploying. |

<a id="en-chat"></a>

### Deploy and chat

For a first chat, search for `Qwen2.5-0.5B-Instruct-GGUF` and download the `Q4_K_M` variant. The file is about 469 MiB, and deployment needs additional disk space.

1. In **My downloads**, select the version and click **Deploy model**.
2. Click **Start chat**. Return later through **Installed models and chats**.
3. While a reply is being generated, click **Stop generating** to stop the request. Your input is kept, and incomplete replies are not saved. Actual cancellation timing depends on local Ollama and the model backend.

**Context length** at the bottom of the chat window defaults to 4,096 tokens. The editable drop-down suggests several lengths from the model size and currently available memory, while allowing other values to be entered and saved. Values outside the suggestions remain selectable. Longer contexts need more memory and may exceed the model's own limit.

To use an existing Ollama installation, select **Existing service · 11434** under **Ollama service**.

![The My downloads page with the Deploy model button](docs/assets/downloads-en.png)

<details>
<summary>View the chat window and history</summary>

![The chat window and conversation history sidebar](docs/assets/chat-en.png)

</details>

<a id="en-manage"></a>

### Manage models and disk space

Select a version in **My downloads** and open **Manage**:

- **Delete downloaded files** removes only that version's downloaded files. A valid deployment and all chats remain available, and you can download the files again.
- **Delete deployed model** removes the deployment from the selected Ollama service. Downloads and chats are kept, and redeploying reuses the existing conversation association. Shared model data may still occupy disk space.

Deleting a deployment requires its Ollama service and never downloads a runtime automatically. On an existing service, other applications may be affected. Archetypes does not directly delete shared Ollama blobs or your own `.ollama` directory.

<a id="en-backup"></a>

### Backups, migration and privacy

Chats are stored in an **unencrypted** `ModIsle.sqlite3` database in the selected data folder; older folders may use `LocalAI.sqlite3`. `.archetypes` backups are also readable. Keep these files private and review their contents before sharing.

1. On the original PC, open the model's chat window and click **Back up**. Save a new `.archetypes` file.
2. On the new PC, deploy the same repository, revision and file variant.
3. Click **Restore** and select the backup. Existing conversations are skipped.

<a id="en-faq"></a>

### Common questions

#### Why are my earlier downloads missing?

Check **Model storage** and return to the folder used for the download. Deleting downloaded files does not remove a valid deployment, and the version can be downloaded again from **My downloads**.

#### What if my PC is low on disk space or memory?

Use **Manage** to remove downloads or deployments separately. For low memory, close other applications or choose a smaller model.

#### Why is a download unavailable?

Some repositories require publisher approval, and some files lack the metadata needed for integrity verification. Select the version to see the reason.

#### How do I change languages or use older data?

Choose **English** or **简体中文** in the sidebar. Archetypes reads older LocalAI data folders and chat backups.

#### How do I report a problem?

Open a [GitHub issue](https://github.com/ArcadiaE/Archetypes/issues) with your app version, Windows version, model name, reproduction steps and error message. For the app-managed service, check `Ollama.log` in the model storage folder. Share only relevant excerpts after removing usernames, private paths and sensitive information.

[开发指南 · Developer guide](docs/development.md) · [组件许可 · Distribution notes](docs/distribution.md)
