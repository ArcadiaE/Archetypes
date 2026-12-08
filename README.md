<p align="center"><img src="docs/assets/banner.svg" alt="模屿 ModIsle"></p>
<p align="center"><a href="#chinese">简体中文</a>　·　<a href="#english">English</a></p>

# 模屿 ModIsle

Windows 本地模型库 · A local model library for Windows

[下载 Windows x64 安装程序 · Download for Windows](https://github.com/ArcadiaE/ModIsle/releases/download/v0.3.0/ModIsle-Setup-0.3.0-x64.exe)　·　[0.3.0 发布说明 · Release notes](https://github.com/ArcadiaE/ModIsle/releases/tag/v0.3.0)

<a id="chinese"></a>
## 简体中文

模屿让你在 Windows 电脑上运行 AI 聊天模型。模型库联网搜索 Hugging Face。选中的模型文件保存在你指定的磁盘上。完成部署后，回答由这台电脑生成，断网也能打开历史对话继续聊。

第一次使用可以试试问模型“周末徒步要带什么？”。下面以项目用于聊天测试的千问模型为例，说明怎样拿到第一条回复。

[安装](#zh-install)　[选模型](#zh-library)　[部署与聊天](#zh-chat)　[换电脑与备份](#zh-backup)　[常见问题](#zh-faq)　[English](#english)

![模型库实景，左栏显示本机配置，右侧可按类型和厂商搜索](docs/assets/library-zh-CN.png)

<a id="zh-install"></a>
### 安装与存储

双击下载的 `ModIsle-Setup-0.3.0-x64.exe`。在“程序安装位置”直接输入路径或点“浏览”，选一个空文件夹，然后点“安装”。安装完成后，开始菜单中会出现 ModIsle。可直接在 GitHub 发布页下载安装程序。此测试版尚未签名。

程序和模型可以放在不同的盘。例如，把程序装在 C 盘，把模型放在 D 盘的个人文件夹。第一次打开应用，在左侧“模型存储位置”点“选择目录”，就能把模型、下载任务和聊天记录放在容量较大的盘上。

安装版默认把数据保存在 `%LOCALAPPDATA%\ModIsle\Data`。同一台电脑上切换存储目录时，应用会显示所选目录中的模型和会话。想回到原来的模型库，就重新选择原目录。

<details><summary>查看安装向导</summary>

<img src="docs/assets/setup-zh-CN.png" width="560" alt="安装向导中的程序目录输入框和浏览按钮">

</details>

<a id="zh-library"></a>
### 选模型并下载

在“浏览模型”输入关键词，例如 `Qwen`，或者先选“图片”，再选“千问（阿里巴巴）”。类型和厂商都可以留在“全部”。结果会显示文件大小和本机容量估算。

第一次试聊时，选择“文字”，搜索 Qwen2.5-0.5B-Instruct-GGUF，找到 Qwen 发布的版本。选择文件名含 Q4_K_M 的一项。这个版本的模型文件约 469 MiB。运行程序和部署所需的磁盘空间另计。

| 页面提示 | 选模型时怎么看 |
| --- | --- |
| 推荐 GPU | 模屿估算所选 NVIDIA 显卡的可用显存足以容纳这个版本。 |
| CPU 可试 | 按当前可用的系统内存估算，可以尝试用 CPU 聊天。 |
| 内存紧张 | 你仍可下载并部署。发送消息时，运行程序才会尝试加载模型。 |
| 磁盘紧张 | 部署还需要存放模型导入后的数据。可以先换一个剩余空间更多的存储目录。 |

模屿会把预计适合本机的结果排在前面。没有检测到 NVIDIA 显卡时，应用用系统内存估算。搜索结果末尾的“加载更多”会向模型库请求下一页。

点“下载模型文件”后，模屿把文件存到本机并校验完整性。下载完成后由你决定是否部署。 图片、视频和 Safetensors 模型目前提供文件下载，生成内容需要另配兼容的运行程序。

<details><summary>查看千问图片模型的筛选结果</summary>

![选择图片类型和千问厂商后的模型列表](docs/assets/image-zh-CN.png)

</details>

<a id="zh-chat"></a>
### 部署与聊天

1. 打开“我的下载”，选中已经下载的 GGUF 聊天模型。
2. 点“部署模型”。模屿会将文件导入本地 Ollama。显存或系统内存偏低时仍可部署。首次使用可能需要联网下载 Ollama。
3. 点“开始聊天”，输入问题并发送。模型此时才开始生成回复。下次可以从“已部署模型与会话”继续原来的对话。

首次部署可以让模屿管理 Ollama。已经在这台电脑上运行 Ollama 的用户也可以选择已有服务。已有服务需监听本机的 11434 端口。

![我的下载页面，部署按钮位于所选模型的下方](docs/assets/downloads-zh-CN.png)

<details><summary>查看聊天和历史记录</summary>

![聊天页中的徒步清单示例及左侧历史记录](docs/assets/chat-zh-CN.png)

</details>

<a id="zh-backup"></a>
### 在另一台电脑继续聊天

在聊天侧栏输入标题或消息里的词，可以找回以前的会话。换电脑时，模型文件和聊天记录分别处理。

1. 在原电脑打开模型的聊天窗口，点“备份聊天”。选一个新的文件名，把生成的 `.modisle` 文件保存在私人目录。备份中的对话可以直接读到。
2. 在新电脑安装模屿，下载并部署相同仓库、相同修订和相同文件版本的模型。聊天备份不包含模型权重。
3. 打开这个模型的聊天窗口，点“恢复聊天”，选中备份文件。恢复会跳过已经存在的会话。

<a id="zh-faq"></a>
### 常见问题

内存不够会怎样？　容量估算只用于排序和提示。实际生成时，如果设备无法加载模型，运行程序会返回错误。下载文件仍需要足够的磁盘空间。

下载中断后怎么继续？　选回原来的模型存储目录，打开“未完成任务”，选择中断的版本。磁盘写满时，先给该盘腾出空间。

为什么只能下载？　应用内聊天支持兼容的 GGUF 模型。图片、视频和 Safetensors 条目可供下载。若列表提示需要发布者批准或缺少校验信息，模屿会显示相应原因。

安装包怎么核对？　v0.3.0 的 EXE 尚无发布者签名。发布页的 SHA256SUMS.txt 可用于核对下载文件是否与该版本一致。未来使用正式证书的版本可在 EXE 的“属性”中查看“数字签名”，核对签名者并打开“详细信息”查看验证结果。

如何切换语言？　在主窗口左侧选择“简体中文”或 English。程序会记住这个设置。历史对话保留原文。

升级会影响旧数据吗？　模屿支持旧版 LocalAI 的数据目录和聊天备份。已有的聊天模型可从“已部署模型与会话”打开。

<a id="english"></a>
## English

ModIsle runs AI chat models on your Windows PC. Its library searches Hugging Face and saves the files you choose to your drive. Once a chat model is deployed, your PC generates the replies. You can reopen a conversation and keep chatting offline.

For a first conversation, try asking “What should I pack for a day hike?” The walkthrough uses the small Qwen model included in the project’s chat tests.

[Install](#en-install)　[Find models](#en-library)　[Deploy and chat](#en-chat)　[Transfer chats](#en-backup)　[FAQ](#en-faq)　[简体中文](#chinese)

![Model library showing the hardware summary, publisher filter and search results](docs/assets/library-en.png)

<a id="en-install"></a>
### Install and choose storage

Open `ModIsle-Setup-0.3.0-x64.exe`. Enter an installation folder or click **Browse**, choose an empty folder and click **Install**. Launch ModIsle from the Start menu. This test release is unsigned. The installer is available on the public GitHub release page.

You can install the app on C and keep the models in a personal folder on D. After launch, use **Choose folder** under **Model storage** for models, download tasks and chat history.

The default data folder for an installed copy is `%LOCALAPPDATA%\ModIsle\Data`. Changing the storage folder opens the library in that location. Select the original folder to see its models and conversations again.

<details><summary>View the installation window</summary>

<img src="docs/assets/setup-en.png" width="560" alt="Setup with an editable installation folder and a Browse button">

</details>

<a id="en-library"></a>
### Find and download a model

In **Explore models**, search for a keyword such as `Qwen`. To find Qwen image models, choose **Image** and **Qwen (Alibaba)**. Leave either filter on All to search more broadly. Each row shows file size and estimated device fit.

For a first chat, select Text and search for Qwen2.5-0.5B-Instruct-GGUF. Look for the repository published by Qwen and select the file with Q4_K_M in its name. The model file is about 469 MiB. The runtime and the imported model use additional disk space.

| Device estimate | How to use it |
| --- | --- |
| GPU recommended | ModIsle estimates that the selected NVIDIA GPU has enough free video memory for this version. |
| Try on CPU | The estimate suggests there is enough available system memory to try chatting on the CPU. |
| Low memory | Download and deployment remain available. The runtime attempts to load the model when you send a message. |
| Low disk space | Importing the model needs extra storage. Choose a folder on a drive with more room. |

Models estimated to fit appear first. When no NVIDIA GPU is detected, ModIsle uses system memory for its estimate. Choose **Load more** to fetch the next page of results.

Click **Download files** to save and verify the files. You can deploy later. Image, video and Safetensors downloads require a compatible runtime to generate content.

<details><summary>View the Qwen image search</summary>

![Image model results filtered to the Qwen publisher](docs/assets/image-en.png)

</details>

<a id="en-chat"></a>
### Deploy and chat

1. Open **My downloads** and select a downloaded GGUF chat model.
2. Click **Deploy model** to import it into local Ollama. The action stays available when memory is low. The first deployment may need internet access to fetch Ollama.
3. Choose **Start chat** and send a question to generate the first reply. Return through **Installed models and chats** to resume later.

For the first deployment, you can let ModIsle manage Ollama. If you already run Ollama on this PC, you can select the existing service. It must be listening on local port 11434.

![My downloads with the Deploy model action available](docs/assets/downloads-en.png)

<details><summary>View chat and history</summary>

![A sample packing-list conversation and the history sidebar](docs/assets/chat-en.png)

</details>

<a id="en-backup"></a>
### Continue a conversation on another PC

Search the chat sidebar for a title or a word from a message to find an earlier conversation. To move to a new computer, transfer the conversations and install the model separately.

1. On the original PC, open the model’s chat window and choose **Back up**. Save the new `.modisle` file in a private folder. Anyone with the file can read the messages.
2. On the new PC, install ModIsle and deploy the same model from the same repository, revision and file variant. The backup contains the conversations only.
3. Open that model’s chat window, choose **Restore** and select the backup file. ModIsle skips conversations that already exist.

<a id="en-faq"></a>
### Common questions

What if my PC runs low on memory? The estimate guides sorting. You can still deploy the model. If it cannot load when you send a message, the runtime reports the error. Downloads need enough free disk space.

How do I resume a download? Select the original model storage folder. Open **Unfinished downloads** and choose the interrupted version. If the drive is full, free space on that drive first.

Why do some entries only offer a download? In-app chat supports compatible GGUF models. Image, video and Safetensors entries provide files for use with a separate runtime. The library also flags repositories that require publisher approval or lack verification data.

How do I check the installer? The v0.3.0 EXE has no publisher signature. Compare its SHA-256 hash with SHA256SUMS.txt on the release page to check the download. On a future signed release, open **Properties**, select **Digital Signatures**, then open **Details** to check the signer and Windows verification result.

How do I change the language? Choose English or 简体中文 in the sidebar. ModIsle remembers your choice. Existing messages keep their original language.

What happens to older data? ModIsle reads earlier LocalAI data folders and chat backups. Previously deployed models remain accessible under **Installed models and chats**.

[开发指南 · Developer guide](docs/development.md)　·　[组件许可 · Distribution notes](docs/distribution.md)　·　[发布签名 · Release signing](docs/signing.md)
