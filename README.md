<a id="chinese"></a>

# 洛维 · Archetypes

<img align="right" width="96" height="96" src="docs/assets/luowei-mark.svg" alt="三条 J 形极轨掠过月面静海，黄绿色亮点标出交点">

洛维是一款 Windows AI 模型库。你可以在洛维里**搜索、下载和管理聊天模型、图片生成模型和视频生成模型**。下载兼容的 GGUF 聊天模型后，直接在洛维里点 **部署模型**，再点 **开始聊天**，就能和运行在自己电脑上的模型对话。图片和视频模型下载后，可以打开文件目录，交给兼容的生成工具使用。

[下载洛维 v0.3.1（Windows x64）](https://github.com/ArcadiaE/Archetypes/releases/download/v0.3.1/Archetypes-Setup-0.3.1-x64.exe) · [发布说明](https://github.com/ArcadiaE/Archetypes/releases/tag/v0.3.1) · [English](#english)

![极轨掠过月面的静海，在边缘留下一处发亮的交点](docs/assets/luowei-orbit.webp)

[安装与存储](#zh-install) · [找模型并下载](#zh-library) · [部署与聊天](#zh-chat) · [换电脑与备份](#zh-backup) · [常见问题](#zh-faq)

## 洛维能做什么

模型库连接 Hugging Face。它是一个发布 AI 模型的网站，洛维把搜索、类型筛选、文件下载和本机管理放在同一个界面里。结果会标明发布者、文件大小和版本。下载前可以先看电脑还有多少空间，下载后可以从 **我的下载** 查看记录，或从 **已下载的模型文件** 打开目录。

| 想做什么 | 在洛维里怎么做 |
| --- | --- |
| 和 AI 聊天 | 在 **文字** 分类下载兼容的 GGUF 聊天模型，在洛维里部署并开始聊天。回复由本机生成，部署完成后可以离线聊天。 |
| 生成图片 | 在 **图片** 分类找模型并下载，通过 **已下载的模型文件** 打开目录，再用兼容的图片生成工具加载。 |
| 生成视频 | 在 **视频** 分类找模型并下载，再用兼容的视频生成工具加载。 |
| 下载 Safetensors 文件 | 在搜索结果里选对应版本，下载后在支持这个模型和文件格式的工具中加载。 |

![模型库界面，左侧显示本机配置，右侧可按类型和发布者筛选](docs/assets/library-zh-CN.png)

<a id="zh-install"></a>

## 安装与存储

1. 下载并双击 `Archetypes-Setup-0.3.1-x64.exe`。此 Windows x64 预览版尚未签名。
2. 在 **程序安装位置** 输入路径，或点 **浏览** 选择空文件夹，再点 **安装**。安装完成后可以直接打开应用，也可以从开始菜单启动。
3. 如果想把模型放到容量更大的磁盘，在主窗口左侧的 **模型存储位置** 点 **选择目录**。例如，程序可以装在 C 盘，模型、下载任务和聊天记录可以保存在 D 盘。

安装版默认使用 `%LOCALAPPDATA%\Archetypes\Data`。切换目录后，应用会显示所选目录里的模型和会话。重新选中原目录即可打开原来的模型库。

<details>
<summary>查看安装向导</summary>

<img src="docs/assets/setup-zh-CN.png" width="560" alt="安装向导里的程序安装位置和浏览按钮">

</details>

<a id="zh-library"></a>

## 找模型并下载

打开 **浏览模型**，输入名称，或先按类型和发布者筛选。例如，类型选 **图片**，发布者选 **千问（阿里巴巴）**，就能浏览千问的图片生成模型。要查看更广的结果，可以将筛选项设为 **全部类型** 和 **全部厂商**。点 **加载更多** 可以查看下一页。

选中一个版本后点 **下载模型文件**。洛维会将文件保存到所选目录并核对完整性。下载中断时，在原来的存储目录打开 **未完成任务**，选中对应版本继续。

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
| **内存紧张** | 可以换一个更小的版本。生成回复时，Ollama 才会尝试把模型加载到内存。 |
| **磁盘紧张** | 下载和部署都要占用磁盘空间。可以选容量更大的存储目录，或先清理当前磁盘。 |

<a id="zh-chat"></a>

## 在洛维里部署并开始聊天

部署就是把下载好的文件导入洛维使用的本地运行程序 Ollama。第一次可以用文件较小的千问版本走一遍流程。

1. 在 **浏览模型** 选择 **文字** 和 **千问（阿里巴巴）**，搜索 `Qwen2.5-0.5B-Instruct-GGUF`。找名称含 `Q4_K_M` 的版本，点 **下载模型文件**。模型文件约 469 MiB，Ollama 和导入后的文件还会占用一些磁盘空间。
2. 在 **我的下载** 选中这个版本，点 **部署模型**。洛维会导入模型。首次部署可能需要联网下载 Ollama。
3. 点 **开始聊天**，在洛维的聊天窗口输入消息并发送。下次可以从左侧的 **已部署模型与会话** 找回原来的对话。部署完成后也可以断网使用。

可以让洛维管理 Ollama。如果你已经运行了 Ollama，在 **Ollama 服务** 里选择已有服务，确认它监听本机的 `11434` 端口。

![我的下载页面，选中已下载的聊天模型后可以部署](docs/assets/downloads-zh-CN.png)

<details>
<summary>查看聊天和历史会话</summary>

![聊天窗口和历史会话侧栏](docs/assets/chat-zh-CN.png)

</details>

<a id="zh-backup"></a>

## 查找、备份和迁移聊天

在聊天侧栏输入会话标题或消息里的词，就能找回以前的对话。换电脑时，可以把聊天备份和模型分别带过去。

1. 在原电脑打开该模型的聊天窗口，点 **备份聊天**，用一个新文件名保存 `.archetypes` 文件。备份里的消息可直接读取，适合保存在私人目录。
2. 在新电脑安装应用，下载并部署同一仓库、同一修订和同一文件版本的模型。备份保存的是聊天记录。
3. 在新电脑打开该模型的聊天窗口，点 **恢复聊天**，选中备份。恢复时会跳过已有的会话。

<a id="zh-faq"></a>

## 常见问题

**下载后去哪里找文件？** 从左侧打开 **已下载的模型文件**。如果切换过存储目录，可以先选回下载时使用的目录。

**电脑放不下模型怎么办？** 点 **模型存储位置** 下的 **选择目录** 换一个磁盘，或者在搜索结果中选更小的版本。如果一个已部署的模型在发送消息时加载失败，也可以先试更小的版本或释放内存。

**为什么有的条目无法下载？** 有些仓库要先获得发布者的授权。有些文件缺少完整性校验所需的信息。选中版本后可以查看该条目的提示。

**如何切换语言？** 在主窗口左侧选择 **简体中文** 或 **English**。应用会记住语言设置，也会保留历史消息的原文。

**怎样使用旧版数据？** 洛维可以读取旧版 LocalAI 的数据目录和聊天备份。已有聊天模型可从 **已部署模型与会话** 打开。

**怎样核对安装包？** 将安装程序的 SHA-256 哈希和发布页的 `SHA256SUMS.txt` 比对。签名和构建信息见文末的发布签名文档。

## English

<img align="right" width="96" height="96" src="docs/assets/luowei-mark.svg" alt="Three J-shaped orbits crossing a lunar sea">

Archetypes is an AI model library for Windows. **Search for, download, and manage chat, image generation, and video generation models** from Hugging Face in one desktop app. For a compatible GGUF chat model, click **Deploy model**, then **Start chat** to use the model on your PC from inside Archetypes. For image and video models, open the downloaded files in a compatible generation tool.

[Download Archetypes v0.3.1 for Windows x64](https://github.com/ArcadiaE/Archetypes/releases/download/v0.3.1/Archetypes-Setup-0.3.1-x64.exe) · [Release notes](https://github.com/ArcadiaE/Archetypes/releases/tag/v0.3.1) · [简体中文](#chinese)

[Install and choose storage](#en-install) · [Find and download models](#en-library) · [Deploy and chat](#en-chat) · [Back up and transfer chats](#en-backup) · [FAQ](#en-faq)

### What you can do

Archetypes browses Hugging Face, a site where developers publish AI models. Search by name or narrow the results by type and publisher. Check file sizes before downloading, review downloads in **My downloads**, and open their folders from **Downloaded model files**.

| Goal | How to do it |
| --- | --- |
| Chat with AI | Download a compatible GGUF model under **Text**, deploy it in Archetypes, and open the chat window. Your PC generates the replies, and deployed models work offline. |
| Generate images | Download a model under **Image**. Open its folder from **Downloaded model files** and load the files in a compatible image generation tool. |
| Generate video | Download a model under **Video** and load its files in a compatible video generation tool. |
| Get Safetensors files | Download the version you want and open it in a tool that supports the model and its file format. |

![Model library showing hardware details, type and publisher filters, and search results](docs/assets/library-en.png)

<a id="en-install"></a>

### Install and choose storage

1. Open `Archetypes-Setup-0.3.1-x64.exe`. This Windows x64 preview is unsigned.
2. Enter an installation path or click **Browse** to choose an empty folder, then click **Install**. Open the app from the installer or from the Start menu.
3. To keep models on a larger drive, click **Choose folder** under **Model storage**. For example, you can install the app on C and keep models, download tasks, and chat history on D.

The default data folder is `%LOCALAPPDATA%\Archetypes\Data`. Switching storage folders opens the library and chats at the selected location. Select the previous folder to return to that library.

<details>
<summary>View the installer</summary>

<img src="docs/assets/setup-en.png" width="560" alt="Installer with an editable path and a Browse button">

</details>

<a id="en-library"></a>

### Find and download models

Open **Explore models** and enter a name, or filter by type and publisher. For example, choose **Image** and **Qwen (Alibaba)** to browse Qwen image generation models. Select **All types** and **All publishers** to broaden the search, and use **Load more** to see the next page.

Select a version and click **Download files**. Archetypes saves the files to your chosen folder and checks their integrity. To resume an interrupted download, open **Unfinished downloads** in the same storage folder and select the model version.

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
| **Low memory** | Try a smaller version. Ollama attempts to load the model into memory when you send a message. |
| **Low disk space** | Both the download and deployment use disk space. Select a storage folder on a larger drive or free space on the current one. |

<a id="en-chat"></a>

### Deploy and chat in Archetypes

Deploying imports the downloaded files into Ollama, the local runtime Archetypes uses for chat. The small Qwen version is one way to try the full flow.

1. In **Explore models**, select **Text** and **Qwen (Alibaba)**, then search for `Qwen2.5-0.5B-Instruct-GGUF`. Select the `Q4_K_M` variant and click **Download files**. The model file is about 469 MiB. Ollama and the imported files use additional disk space.
2. Select the version under **My downloads** and click **Deploy model** to import it. The first deployment may need an internet connection to download Ollama.
3. Click **Start chat**, type a message, and send it from the chat window. Open **Installed models and chats** to resume the conversation later. Chat works offline once the model is deployed.

Archetypes can manage Ollama for you. If you already run Ollama on this PC, select the existing service under **Ollama service** and make sure it listens on local port `11434`.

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

**Where are my downloaded files?** Open **Downloaded model files** in the sidebar. If you switched storage folders, select the folder you used for the download.

**What if the model is too large for my PC?** Select a different drive with **Choose folder** or download a smaller variant. If a deployed model fails to load when you send a message, try a smaller variant or free some memory.

**Why is a download unavailable?** Some repositories require publisher approval, or lack the file information needed to verify the download. Select the version to see the reason.

**How do I switch languages?** Choose **English** or **简体中文** in the sidebar. The app remembers the choice and preserves the original language of saved messages.

**Can I use data from the earlier app?** Archetypes reads older LocalAI data folders and chat backups. Open **Installed models and chats** to access models already deployed.

**How do I check the installer?** Compare its SHA-256 hash with `SHA256SUMS.txt` on the release page. See the release signing notes below for build and signature details.

[开发指南 · Developer guide](docs/development.md) · [组件许可 · Distribution notes](docs/distribution.md) · [发布签名 · Release signing](docs/signing.md)
