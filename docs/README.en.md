<p align="center"><img src="assets/banner.svg" alt="ModIsle for Windows"></p>

<p align="center"><a href="../README.md">简体中文</a> · English</p>

# ModIsle

Find text, image and video models for your Windows PC. Check the estimated memory requirements before downloading. Once a chat model is set up, you can chat offline and pick up the conversation later.

[Download the Windows installer (64-bit)](https://github.com/ArcadiaE/ModIsle/releases/download/v0.2.1/ModIsle-Setup-0.2.1-x64.exe) · [Version 0.2.1 release notes](https://github.com/ArcadiaE/ModIsle/releases/tag/v0.2.1)

Upgrading from LocalAI? ModIsle uses your existing model folder and chat history.

## Contents

[Install](#install) · [Choose a model](#models) · [Chat and history](#chat) · [Switch languages](#language) · [Common questions](#help)

<a id="install"></a>
## Install

1. Sign in to a GitHub account with access to this private repository. Use the download link above on your Windows PC.
2. Double-click `ModIsle-Setup-0.2.1-x64.exe`. Choose English in the top-right corner of the window and click **Install**.
3. Click **Open ModIsle**. Next time, look for `ModIsle` in the Start menu.

<img src="assets/setup-en.png" width="540" alt="Windows setup with a language selector and an Install button">

The installer includes Python and the desktop interface libraries. This test build is unsigned, so Windows may display a publisher prompt.

<a id="models"></a>
## Choose a model

Choose Text, Image or Video, then a publisher. Leave either filter on All to browse more broadly. Use a keyword with either filter. Publishers correspond to Hugging Face accounts. You can also type an account name.

![Model library showing available memory, file sizes and estimated device fit](assets/library-en.png)

1. For chat, select Text and search for a model. Try `Qwen2.5-0.5B`. The app searches online for downloadable chat models.
2. Compare **File size** and **Device fit**. Open **Files and requirements** to see the memory and disk estimate. A test run checks whether the chosen model actually works.
3. Click **Download and set up**. The app verifies the files. It may also download Ollama, the program that runs models locally. When the test reply succeeds, click **Start chat**. If the hardware estimate is low, you can confirm and continue. The download needs sufficient free disk space.

For Qwen image models, choose **Image** and **Qwen (Alibaba)**, then click **Download files**. Use **Downloaded model files** to open the saved folder. Image, video and Safetensors downloads require a compatible runtime for inference.

![Image models from the Qwen publisher](assets/image-en.png)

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

**Why is there no GPU recommendation?** ModIsle checks free video memory on NVIDIA cards. If that reading is unavailable, it estimates fit using system memory. Try a smaller model and check **Files and requirements**.

**Where are the build instructions?** See the [developer guide](development.md). The [component inventory](distribution.md) lists the remaining distribution checks.
