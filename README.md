<p align="center"><img src="docs/assets/banner.svg" alt="LocalAI Windows 桌面应用"></p>

<p align="center">简体中文 · <a href="docs/README.en.md">English</a></p>

# LocalAI

在自己的 Windows 电脑上下载 AI 模型，和它聊天。下次打开应用，还能找到上次的对话。首次下载需要联网，装好的模型可以离线使用。

[下载 Windows 安装程序（64 位）](https://github.com/ArcadiaE/LocalAI-App/releases/download/v0.2.0/LocalAI-Setup-0.2.0-x64.exe)　·　[查看 0.2.0 测试版](https://github.com/ArcadiaE/LocalAI-App/releases/tag/v0.2.0)

## 目录

[安装应用](#install) · [选一个模型](#models) · [聊天与历史记录](#chat) · [切换语言](#language) · [常见问题](#help)

<a id="install"></a>
## 安装应用

1. 在 Windows 电脑上点击上方下载链接。仓库目前是私有的，请先登录有访问权限的 GitHub 账号。
2. 双击下载的 `LocalAI-Setup-0.2.0-x64.exe`。在安装向导右上角选“简体中文”，然后点“安装”。
3. 安装完成后点“打开 LocalAI”。以后也可以在开始菜单搜索 `LocalAI App`。

<img src="docs/assets/setup-zh-CN.png" width="540" alt="Windows 安装向导，右上角可选语言，右下角是安装按钮">

安装包已附带应用所需的 Python 和界面运行库。此测试版尚未签名，Windows 可能显示发布者提示。

<a id="models"></a>
## 选一个模型

模型决定谁来回答你的问题。各个版本的文件大小不同。第一次使用时，可以先试一个体积较小、标为“推荐 GPU”的版本。

![模型下载页显示显卡、文件大小和各版本的本机估算](docs/assets/library-zh-CN.png)

1. 在搜索框输入模型名称或发布者，例如 `Qwen2.5-0.5B`。应用会联网查找可下载的聊天模型。
2. 查看“文件大小”和“本机估算”。点“文件与依据”可以查看需要多少内存和磁盘空间。推荐表示容量估算，实际运行效果要等部署后才能确认。
3. 选中版本，点“下载并部署”。应用会校验文件。首次使用时还可能下载本地运行程序 Ollama。等到显示“本机试跑通过”，就能点“开始聊天”。

<a id="chat"></a>
## 聊天与历史记录

输入消息后按 Enter。重开应用时，点左侧“已部署模型与会话”，选择原来的模型，就能继续聊。聊天侧栏可以按标题或正文搜索，也可以重命名、备份和恢复对话。

![聊天窗口展示示例徒步清单，左侧可以搜索历史会话](docs/assets/chat-zh-CN.png)

图中使用示例对话。自己的记录保存在所选数据目录中。换电脑时可以用“备份聊天”导出记录，再在另一台电脑的同一模型版本中点“恢复聊天”。备份文件是明文，请妥善保管。

<a id="language"></a>
## 切换语言

打开应用主窗口，在左上角的语言框中选择 `English` 或“简体中文”。应用会记住选择。历史消息保留输入时的语言。下载或生成回复期间，请等当前任务结束后再切换。

<a id="help"></a>
## 常见问题

**没有网络还能用吗？** 已部署的模型可以在本机续聊。搜索和首次下载需要联网。

**为什么没有推荐 GPU 的版本？** 当前版本读取 NVIDIA 显卡的可用显存。读不到显存时，应用按系统内存估算。可以选择更小的模型，并查看“文件与依据”。

**在哪里看源码和构建说明？** 见[开发指南](docs/development.md)。随安装包提供的第三方声明见[组件许可说明](docs/distribution.md)。
