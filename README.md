<p align="center"><img src="docs/assets/banner.svg" alt="模屿 ModIsle"></p>
<p align="center"><a href="#chinese">简体中文</a>　·　<a href="#english">English</a></p>

# 模屿 ModIsle

Windows 本地模型库 · A local model library for Windows

[下载 Windows x64 安装程序 · Download for Windows](https://github.com/ArcadiaE/ModIsle/releases/download/v0.3.0/ModIsle-Setup-0.3.0-x64.exe)　·　[0.3.0 发布说明 · Release notes](https://github.com/ArcadiaE/ModIsle/releases/tag/v0.3.0)

<a id="chinese"></a>
## 简体中文

在自己的电脑上挑选 AI 模型，下载后可以先收藏，想用时再部署。已部署的聊天模型支持离线续聊。

[安装](#zh-install)　[选模型](#zh-library)　[部署与聊天](#zh-chat)　[常见问题](#zh-faq)　[English](#english)

![模型库实景，左栏显示本机配置，右侧可按类型和厂商搜索](docs/assets/library-zh-CN.png)

<a id="zh-install"></a>
### 安装与存储

双击下载的 `ModIsle-Setup-0.3.0-x64.exe`。在“程序安装位置”直接输入路径或点“浏览”，选一个空文件夹，然后点“安装”。安装完成后，开始菜单中会出现 ModIsle。此测试版尚未签名，下载私有仓库附件需要登录有访问权限的 GitHub 账号。

**程序和模型可以放在不同的盘。** 安装向导决定程序放在哪里。第一次打开应用，在左侧“模型存储位置”点“选择目录”，就能把模型、下载任务和聊天记录放在容量较大的盘上。

<details><summary>查看安装向导</summary>

<img src="docs/assets/setup-zh-CN.png" width="560" alt="安装向导中的程序目录输入框和浏览按钮">

</details>

<a id="zh-library"></a>
### 选模型并下载

在“浏览模型”输入关键词，例如 `Qwen`，或者先选“图片”，再选“千问（阿里巴巴）”。类型和厂商都可以留在“全部”。结果会显示文件大小和本机容量估算。

点“下载模型文件”后，模屿把文件存到本机并校验完整性。**下载完成后由你决定是否部署。** 图片、视频和 Safetensors 模型目前提供文件下载，生成内容需要另配兼容的运行程序。

<details><summary>查看千问图片模型的筛选结果</summary>

![选择图片类型和千问厂商后的模型列表](docs/assets/image-zh-CN.png)

</details>

<a id="zh-chat"></a>
### 部署与聊天

1. 打开“我的下载”，选中已经下载的 GGUF 聊天模型。
2. 点“部署模型”。模屿会将文件导入本地 Ollama。显存或系统内存偏低时仍可部署。首次使用可能需要联网下载 Ollama。
3. 点“开始聊天”，输入问题并发送。模型此时才开始生成回复。下次可以从“已部署模型与会话”继续原来的对话。

![我的下载页面，部署按钮位于所选模型的下方](docs/assets/downloads-zh-CN.png)

<details><summary>查看聊天和历史记录</summary>

![聊天页中的徒步清单示例及左侧历史记录](docs/assets/chat-zh-CN.png)

历史记录可以按标题和消息搜索。换电脑前，可在聊天页备份，然后在另一台电脑的同一模型版本中恢复。备份为明文，请保存在私人目录。

</details>

<a id="zh-faq"></a>
### 常见问题

**内存不够会怎样？** 容量估算只用于排序和提示。实际生成时，如果设备无法加载模型，运行程序会返回错误。下载文件仍需要足够的磁盘空间。

**如何切换语言？** 在主窗口左侧选择“简体中文”或 English。程序会记住这个设置。历史对话保留原文。

**升级会影响旧数据吗？** 模屿支持旧版 LocalAI 的数据目录和聊天备份。已有的聊天模型可从“已部署模型与会话”打开。

<a id="english"></a>
## English

Browse AI models for your PC. Download a model today and deploy it when you want to use it. Deployed chat models can continue conversations offline.

[Install](#en-install)　[Find models](#en-library)　[Deploy and chat](#en-chat)　[FAQ](#en-faq)　[简体中文](#chinese)

![Model library showing the hardware summary, publisher filter and search results](docs/assets/library-en.png)

<a id="en-install"></a>
### Install and choose storage

Open `ModIsle-Setup-0.3.0-x64.exe`. Enter an installation folder or click **Browse**, choose an empty folder and click **Install**. Launch ModIsle from the Start menu. This test release is unsigned. Sign in with repository access to download the private release.

**Program files and models can live on different drives.** The installer selects the program directory. After launch, use **Choose folder** under **Model storage** for models, download tasks and chat history.

<details><summary>View the installation window</summary>

<img src="docs/assets/setup-en.png" width="560" alt="Setup with an editable installation folder and a Browse button">

</details>

<a id="en-library"></a>
### Find and download a model

In **Explore models**, search for a keyword such as `Qwen`. To find Qwen image models, choose **Image** and **Qwen (Alibaba)**. Leave either filter on All to search more broadly. Each row shows file size and estimated device fit.

Click **Download files** to save and verify the files. **Deployment is a separate action.** Image, video and Safetensors downloads require a compatible runtime to generate content.

<details><summary>View the Qwen image search</summary>

![Image model results filtered to the Qwen publisher](docs/assets/image-en.png)

</details>

<a id="en-chat"></a>
### Deploy and chat

1. Open **My downloads** and select a downloaded GGUF chat model.
2. Click **Deploy model** to import it into local Ollama. The action stays available when memory is low. The first deployment may need internet access to fetch Ollama.
3. Choose **Start chat** and send a question to generate the first reply. Return through **Installed models and chats** to resume later.

![My downloads with the Deploy model action available](docs/assets/downloads-en.png)

<details><summary>View chat and history</summary>

![A sample packing-list conversation and the history sidebar](docs/assets/chat-en.png)

Search saved conversations by title or message. Use **Back up** to transfer chats to the same model version on another PC. Backups contain readable text and should be kept private.

</details>

<a id="en-faq"></a>
### Common questions

**What if my PC runs low on memory?** The estimate guides sorting. You can still deploy the model. If it cannot load when you send a message, the runtime reports the error. Downloads need enough free disk space.

**How do I change the language?** Choose English or 简体中文 in the sidebar. ModIsle remembers your choice. Existing messages keep their original language.

**What happens to older data?** ModIsle reads earlier LocalAI data folders and chat backups. Previously deployed models remain accessible under **Installed models and chats**.

[开发指南 · Developer guide](docs/development.md)　·　[组件许可 · Distribution notes](docs/distribution.md)
