<a id="chinese"></a>

![洛维 Archetypes，极轨划过月面，群山倒映在静海中](docs/assets/archetypes.svg)

用洛维，你可以在 Windows 电脑上下载、部署和运行 AI 模型。洛维会根据可用内存和显存推荐适合的版本。聊天模型部署完成后，即使断网也能继续对话。聊天记录保存在本机。

[下载洛维 v0.3.2（Windows x64）](https://github.com/ArcadiaE/Archetypes/releases/download/v0.3.2/Archetypes-Setup-0.3.2-x64.exe) · [发布说明](https://github.com/ArcadiaE/Archetypes/releases/tag/v0.3.2) · [English](#english)

[安装与存储](#zh-install) · [找模型并下载](#zh-library) · [部署与聊天](#zh-chat) · [换电脑与备份](#zh-backup) · [常见问题](#zh-faq)

## 洛维能做什么

| 功能 | 使用方法 |
| --- | --- |
| 挑选模型 | 在“浏览模型”中搜索名称，也可以按类型和厂商筛选。洛维会把预计适合这台电脑的版本排在前面。 |
| 本地聊天 | 兼容的 GGUF 聊天模型支持本地部署，部署完成后可以离线使用。 |
| 查找历史对话 | 在左侧打开“已部署模型与会话”，选择模型后即可按标题或消息内容查找对话。 |
| 下载图片和视频模型 | 在“图片”或“视频”分类下载模型文件，生成内容时用相应的图片或视频工具加载。 |

![模型库界面，左侧显示本机配置，右侧可按类型和发布者筛选](docs/assets/library-zh-CN.png)

<a id="zh-install"></a>

## 安装与存储

1. 下载 `Archetypes-Setup-0.3.2-x64.exe`。如果 Edge 提示该文件不常下载，请先确认下载来源是本项目的 GitHub 发布页。在 Edge 下载列表中点击文件旁的“…”并选择“保留”。如果仍需确认，展开“显示更多”，选择“仍然保留”。
2. 双击安装包。在“程序安装位置”选择一个空文件夹，点击“安装”。安装完成后，可以在 Windows 开始菜单中找到 Archetypes。
3. 打开洛维，在左侧“模型存储位置”下点击“选择目录”。程序和模型可以分盘存放，例如将程序装在 C 盘，将模型和聊天记录保存在 D 盘。

首次安装时，默认数据目录为 `%LOCALAPPDATA%\Archetypes\Data`。切换目录后，洛维会显示所选目录中的模型和会话。

<details>
<summary>查看安装向导</summary>

<img src="docs/assets/setup-zh-CN.png" width="560" alt="安装向导里的程序安装位置和浏览按钮">

</details>

<a id="zh-library"></a>

## 找模型并下载

在洛维的“浏览模型”中输入名称，即可搜索 Hugging Face 上的模型。想找千问的图片模型，可以将类型设为“图片”，厂商设为“千问（阿里巴巴）”。也可以保留默认的“全部类型”和“全部厂商”。点击“加载更多”可查看下一页。

搜索结果会列出每个版本的文件大小。左侧“模型存储位置”下方显示当前磁盘的剩余空间。选好版本后，点击“下载模型文件”，洛维会在下载完成后校验文件。

在洛维主窗口顶部点击“我的下载”，即可查看下载记录。需要查看文件时，在左侧“已下载的模型文件”中选择对应版本，洛维就会打开它所在的文件夹。下载中断后，可在窗口底部的“未完成任务”中继续下载。

<details>
<summary>查看千问图片模型的筛选结果</summary>

![图片类型和千问发布者筛选下的结果](docs/assets/image-zh-CN.png)

</details>

### 怎么看设备提示

洛维会根据本机的可用显存、内存和磁盘空间，优先显示预计适合本机的聊天模型。没有检测到 NVIDIA 显卡时，会用系统内存估算 CPU 运行所需的空间。

| 提示 | 怎么选 |
| --- | --- |
| **推荐 GPU** | 所选 NVIDIA 显卡的可用显存预计够用，可以先试这个版本。 |
| **CPU 可试** | 按目前的可用内存估算，可以尝试在 CPU 上运行。 |
| **内存紧张** | 仍可下载和部署。模型在生成回复时可能因内存不足而无法加载。 |
| **磁盘紧张** | 下载和部署都要占用磁盘空间。可以选容量更大的存储目录，或先清理当前磁盘。 |

<a id="zh-chat"></a>

## 部署聊天模型

以千问为例，搜索 `Qwen2.5-0.5B-Instruct-GGUF`，选择文件名含 `Q4_K_M` 的版本。这个版本的模型文件约 469 MiB，部署时还需要额外的磁盘空间。

下载完成后，打开“我的下载”，选中这个版本并点击“部署模型”。首次部署可能需要联网下载 Ollama。洛维通过它在本机运行聊天模型。

部署完成后，点击“开始聊天”即可打开对话窗口。下次打开洛维时，可以在左侧的“已部署模型与会话”中继续上次的对话。

如果电脑上已经运行了 Ollama，可在左侧“Ollama 服务”中选择“已有服务 · 11434”。

![我的下载页面，选中已下载的聊天模型后可以部署](docs/assets/downloads-zh-CN.png)

<details>
<summary>查看聊天和历史会话</summary>

![聊天窗口和历史会话侧栏](docs/assets/chat-zh-CN.png)

</details>

<a id="zh-backup"></a>

## 查找、备份和迁移聊天

在聊天侧栏输入会话标题或消息里的词，就能找回以前的对话。换电脑时，可以把聊天备份和模型分别带过去。

1. 在原电脑打开该模型的聊天窗口，点击“备份聊天”，用一个新文件名保存 `.archetypes` 文件。备份里的消息可直接读取，适合保存在私人目录。
2. 在新电脑安装应用，下载并部署同一仓库、同一修订和同一文件版本的模型。备份保存的是聊天记录。
3. 在新电脑打开该模型的聊天窗口，点击“恢复聊天”，选中备份。恢复时会跳过已有的会话。

<a id="zh-faq"></a>

## 常见问题

### 为什么找不到以前下载的模型？

在洛维左侧检查“模型存储位置”。如果更换过目录，点击“选择目录”切回下载时使用的文件夹。

### 磁盘或内存不足怎么办？

磁盘空间不足时，可以在洛维中更换模型存储位置。内存紧张时仍可下载和部署。若发送消息时模型加载失败，可关闭占用内存的程序或选择更小的版本。

### 为什么有的条目无法下载？

有些仓库要先获得发布者的授权。有些文件缺少完整性校验所需的信息。选中版本后可以查看该条目的提示。

### 如何切换语言？

在主窗口左侧选择“简体中文”或“English”。应用会记住语言设置，也会保留历史消息的原文。

### 怎样使用旧版数据？

洛维可以读取旧版 LocalAI 的数据目录和聊天备份。在洛维左侧的“已部署模型与会话”中可以找到原来的聊天模型。

## English

<img align="right" width="88" height="88" src="docs/assets/luowei-mark.svg" alt="Archetypes">

Archetypes lets you run AI on your Windows PC. It suggests chat models based on your available memory and disk space. Once you deploy a model, you can chat offline and pick up saved conversations on the same computer.

[Download Archetypes v0.3.2 for Windows x64](https://github.com/ArcadiaE/Archetypes/releases/download/v0.3.2/Archetypes-Setup-0.3.2-x64.exe) · [Release notes](https://github.com/ArcadiaE/Archetypes/releases/tag/v0.3.2) · [简体中文](#chinese)

[Install and choose storage](#en-install) · [Find and download models](#en-library) · [Deploy and chat](#en-chat) · [Back up and transfer chats](#en-backup) · [FAQ](#en-faq)

### What you can do

| Task | Where to start |
| --- | --- |
| Choose a model | Search by name in Explore models or filter by type and publisher. Versions likely to fit your PC appear first. |
| Chat locally | Download a compatible GGUF chat model. In My downloads, select that version and click Deploy model. |
| Resume a conversation | Open Installed models and chats in the sidebar. Select a model and search its history by title or message. |
| Download image and video models | Choose Image or Video to download files for use in a compatible generation tool. |

![Model library showing hardware details, type and publisher filters, and search results](docs/assets/library-en.png)

<a id="en-install"></a>

### Install and choose storage

1. Download `Archetypes-Setup-0.3.2-x64.exe`. If Edge says the file is uncommon, check that it came from this project’s GitHub release page. In the Edge downloads list, open the menu next to the file and choose **Keep**. If prompted, select **Show more** and **Keep anyway**.
2. Enter an installation path or click **Browse** to choose an empty folder, then click **Install**. Open the app from the installer or from the Start menu.
3. To keep models on a larger drive, click **Choose folder** under **Model storage**. For example, you can install the app on C and keep models, download tasks, and chat history on D.

The default data folder is `%LOCALAPPDATA%\Archetypes\Data`. Switching storage folders opens the library and chats at the selected location. Select the previous folder to return to that library.

<details>
<summary>View the installer</summary>

<img src="docs/assets/setup-en.png" width="560" alt="Installer with an editable path and a Browse button">

</details>

<a id="en-library"></a>

### Find and download models

In **Explore models**, search Hugging Face by model name. To find Qwen image models, choose **Image** and **Qwen (Alibaba)**. Both filters are optional. Click **Load more** to see the next page.

Compare file sizes in the results with the free space shown under **Model storage** in the sidebar. Select a version and click **Download files**. Archetypes verifies the files when the download finishes.

Open **My downloads** at the top of the app to review saved models. To open a folder, select **Downloaded model files** in the Archetypes sidebar and choose the version. To resume an interrupted download, open **Unfinished downloads** at the bottom of the window.

<details>
<summary>View the Qwen image search</summary>

![Image model results filtered to Qwen](docs/assets/image-en.png)

</details>

#### Read the hardware estimates

Archetypes puts chat models that are likely to fit your PC first, based on available graphics memory, system memory, and disk space. If it detects no NVIDIA GPU, it uses system memory to estimate whether a model can run on the CPU.

| Estimate | How to use it |
| --- | --- |
| **GPU recommended** | The selected NVIDIA GPU is estimated to have enough free memory to try this version. |
| **Try on CPU** | The estimate suggests there is enough available system memory to try running on the CPU. |
| **Low memory** | You can still download and deploy this version. It may fail to load when you send a message. |
| **Low disk space** | Both the download and deployment use disk space. Select a storage folder on a larger drive or free space on the current one. |

<a id="en-chat"></a>

### Deploy and chat in Archetypes

For a first chat, search for `Qwen2.5-0.5B-Instruct-GGUF` and download the `Q4_K_M` variant. The file is about 469 MiB. Deployment uses additional disk space.

Select the downloaded version in **My downloads** and click **Deploy model**. The first deployment may need an internet connection to download Ollama, the software that runs the model locally.

Once deployment finishes, click **Start chat** to open the conversation. To return later, open **Installed models and chats** in the sidebar.

If you already run Ollama on this PC, select **Existing service · 11434** under **Ollama service**.

![The My downloads page with the Deploy model button](docs/assets/downloads-en.png)

<details>
<summary>View the chat window and history</summary>

![The chat window and conversation history sidebar](docs/assets/chat-en.png)

</details>

<a id="en-backup"></a>

### Find, back up, and transfer chats

Search the chat sidebar by title or message text. To move to another computer, transfer your chat backup and deploy the model there.

1. On the original PC, open the model’s chat window. Click **Back up** and save the `.archetypes` file under a new name. The messages in the file are readable, so save it in a private location.
2. On the new PC, install the app and deploy the same model from the same repository, revision, and file variant. The backup holds your conversations.
3. In that model’s chat window, click **Restore** and select the file. Archetypes skips conversations you already have.

<a id="en-faq"></a>

### Common questions

#### Why are my earlier downloads missing?

Check **Model storage** in the Archetypes sidebar. If you switched folders, select **Choose folder** and return to the one you used for the download.

#### What if the model is too large for my PC?

Select a different drive with **Choose folder** or download a smaller variant. If a deployed model fails to load when you send a message, try a smaller variant or free some memory.

#### Why is a download unavailable?

Some repositories require publisher approval, or lack the file information needed to verify the download. Select the version to see the reason.

#### How do I switch languages?

Choose **English** or **简体中文** in the sidebar. The app remembers the choice and preserves the original language of saved messages.

#### Can I use data from the earlier app?

Archetypes reads older LocalAI data folders and chat backups. Open **Installed models and chats** to access models already deployed.

[开发指南 · Developer guide](docs/development.md) · [组件许可 · Distribution notes](docs/distribution.md)
