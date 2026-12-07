<p align="center"><img src="assets/banner.svg" alt="LocalAI for Windows"></p>

<p align="center"><a href="../README.md">简体中文</a> · English</p>

# LocalAI

Download an AI model to your Windows PC and chat with it. Reopen a conversation whenever you want. Once a model has been set up, you can use it offline.

[Download the Windows installer (64-bit)](https://github.com/ArcadiaE/LocalAI-App/releases/download/v0.2.0/LocalAI-Setup-0.2.0-x64.exe) · [Version 0.2.0 release notes](https://github.com/ArcadiaE/LocalAI-App/releases/tag/v0.2.0)

## Contents

[Install](#install) · [Choose a model](#models) · [Chat and history](#chat) · [Switch languages](#language) · [Common questions](#help)

<a id="install"></a>
## Install

1. Sign in to a GitHub account with access to this private repository. Use the download link above on your Windows PC.
2. Double-click `LocalAI-Setup-0.2.0-x64.exe`. Choose English in the top-right corner of the window and click **Install**.
3. Click **Open LocalAI**. Next time, look for `LocalAI App` in the Start menu.

<img src="assets/setup-en.png" width="540" alt="Windows setup with a language selector and an Install button">

The installer includes Python and the desktop interface libraries. This test build is unsigned, so Windows may display a publisher prompt.

<a id="models"></a>
## Choose a model

A model is the part that writes your replies. Downloads come in different sizes. A small version marked **GPU recommended** is a good place to start if one fits your graphics card.

![Model library showing available memory, file sizes and estimated device fit](assets/library-en.png)

1. Search for a model or publisher. Try `Qwen2.5-0.5B`. The app searches online for downloadable chat models.
2. Compare **File size** and **Device fit**. Open **Files and requirements** to see the memory and disk estimate. A test run checks whether the chosen model actually works.
3. Click **Download and set up**. The app verifies the files. It may also download Ollama, the program that runs models locally. When the test reply succeeds, click **Start chat**.

<a id="chat"></a>
## Chat and history

Press Enter to send a message. The next time you open the app, choose **Installed models and chats** and select the same model. Use the chat sidebar to search titles and messages, rename a conversation or make a backup.

![Chat window showing a sample packing list and previous messages](assets/chat-en.png)

The screenshot uses a sample conversation. Your own chats are saved in the data folder you selected. To move them to another computer, choose **Back up**, then **Restore** under the same model version on the other PC. Store backup files somewhere private because they contain readable chat text.

<a id="language"></a>
## Switch languages

In the main window, use the language selector near the top left to choose English or 简体中文. The app remembers the setting. Messages keep their original language. Finish any active download or reply before switching.

<a id="help"></a>
## Common questions

**Can I use it without internet?** Installed models can chat offline. Search and first-time downloads require an internet connection.

**Why is there no GPU recommendation?** LocalAI checks free video memory on NVIDIA cards. If that reading is unavailable, it estimates fit using system memory. Try a smaller model and check **Files and requirements**.

**Where are the build instructions?** See the [developer guide](development.md). The [component inventory](distribution.md) lists the remaining distribution checks.
