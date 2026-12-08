<a id="chinese"></a>

# 洛维 · Archetypes

<img align="right" width="96" height="96" src="docs/assets/luowei-mark.svg" alt="洛维标志，由三条回弯的线构成">

洛维是一款 Windows AI 模型库。你可以从 Hugging Face 查找并下载文字、图片和视频模型。下载兼容的 GGUF 聊天模型后，点一下「部署模型」，就能在应用里和本机运行的模型对话。

[下载 ModIsle v0.3.0（Windows x64）](https://github.com/ArcadiaE/ModIsle/releases/download/v0.3.0/ModIsle-Setup-0.3.0-x64.exe) · [发布说明](https://github.com/ArcadiaE/ModIsle/releases/tag/v0.3.0) · [English](#english)

![极轨掠过月面的静海，在边缘留下一处发亮的交点](docs/assets/luowei-orbit.webp)

## 安装

运行下载的安装程序，选择安装目录。安装完成后，可以从安装向导直接打开应用。

## 找模型并下载

在 **浏览模型** 输入模型名，或按类型和厂商筛选。比如，类型选 **图片**、厂商选 **千问（阿里巴巴）**，就能浏览千问的图像生成模型。选中版本后可以查看文件大小，再点 **下载模型文件**。

下载结束后，从左侧的 **已下载的模型文件** 打开模型所在目录。图片、视频和 Safetensors 模型可在兼容的工具里使用。

<details>
<summary>查看模型库界面（v0.3.0）</summary>

![模型库中的类型筛选、文件大小和本机配置](docs/assets/library-zh-CN.png)

</details>

## 部署模型并聊天

1. 在 **浏览模型** 中选择 **文字** 和厂商 **千问（阿里巴巴）**，搜索 `Qwen2.5-0.5B-Instruct-GGUF`。选中名称含 `Q4_K_M` 的版本并下载，文件约 469 MiB。
2. 在 **我的下载** 选中该模型，点 **部署模型**。洛维通过本机的 Ollama 运行兼容的 GGUF 聊天模型，首次部署可能需要联网下载 Ollama。
3. 部署完成后，点 **开始聊天**。下次可以从左侧的 **已部署模型与会话** 打开历史对话。已经部署的模型可以离线聊天。

如果本机的 `11434` 端口已经运行 Ollama，可以在左侧的 **Ollama 服务** 中选用已有服务。

## 管理下载和聊天记录

- **更改存储目录。** 在左侧 **模型存储位置** 点 **选择目录**。安装版默认使用 `%LOCALAPPDATA%\ModIsle\Data`。
- **继续下载。** 下载中断后，点 **未完成任务**，选中对应的模型版本。
- **查找会话。** 在聊天窗口的侧栏搜索标题或消息内容。
- **备份和恢复。** 在聊天窗口点 **备份聊天**，保存 `.modisle` 文件。换电脑时，先部署同一仓库、同一修订和同一文件版本的模型，再到聊天窗口点 **恢复聊天**。

## English

Archetypes is an AI model library for Windows. Find and download text, image, and video models from Hugging Face. For compatible GGUF chat models, click **Deploy model** to run the model on your PC and chat with it in the app.

[Download ModIsle v0.3.0 for Windows x64](https://github.com/ArcadiaE/ModIsle/releases/download/v0.3.0/ModIsle-Setup-0.3.0-x64.exe) · [Release notes](https://github.com/ArcadiaE/ModIsle/releases/tag/v0.3.0) · [简体中文](#chinese)

### Install

Run the installer and choose an installation folder. You can launch the app when setup finishes.

### Find and download models

Under **Explore models**, search by name or filter by type and publisher. For example, select **Image** and **Qwen (Alibaba)** to browse Qwen’s image generation models. Select a version to check its size, then click **Download files**.

When the download finishes, use **Downloaded model files** in the sidebar to open the model’s folder. You can use image, video, and Safetensors models with a compatible tool.

<details>
<summary>View the model library (v0.3.0)</summary>

![Model type filters, file sizes, and local hardware details](docs/assets/library-en.png)

</details>

### Deploy a model and start chatting

1. Under **Explore models**, select **Text** and **Qwen (Alibaba)**, then search for `Qwen2.5-0.5B-Instruct-GGUF`. Download the `Q4_K_M` variant, which is about 469 MiB.
2. Select the model under **My downloads** and click **Deploy model**. Archetypes runs compatible GGUF chat models through local Ollama and may need to download Ollama the first time.
3. Click **Start chat**. To pick up a conversation later, open **Installed models and chats** in the sidebar. Chat works offline once the model is deployed.

If Ollama is already running locally on port `11434`, select the existing service under **Ollama service**.

### Manage downloads and chats

- **Change storage.** Under **Model storage**, click **Choose folder**. The default for an installed copy is `%LOCALAPPDATA%\ModIsle\Data`.
- **Resume a download.** Open **Unfinished downloads** and select the model version you were downloading.
- **Find a conversation.** Search for a title or message text in the chat sidebar.
- **Back up and restore.** Click **Back up** in the chat window and save the `.modisle` file. On the new PC, deploy the same model from the same repository, revision, and file variant. Then open its chat window and click **Restore**.

[开发指南 · Developer guide](docs/development.md) · [组件许可 · Distribution notes](docs/distribution.md) · [发布签名 · Release signing](docs/signing.md)
