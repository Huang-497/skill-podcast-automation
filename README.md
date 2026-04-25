# 🎙️ Podcast Automation Skill for OpenClaw

**Podcast Automation** 是一个专为 [OpenClaw](https://github.com/openclaw/openclaw) 设计的全自动播客流水线 Skill。它能帮你打造一个 **365 天无需人工干预** 的 AI 播客电台——从每日新闻抓取、文稿撰写、多角色语音合成、底层 BGM 混音，到最后的浏览器全自动发版上传，实现了真正的全链路闭环。

## ⚠️ 依赖与前提条件 (Prerequisites)

在开始之前，请确保你的机器和 OpenClaw 环境满足以下条件：

1. **`ffmpeg` (系统级依赖)**：用于底层音频分块拼接与极低内存混音。请确保你的宿主机（或容器）已安装 `ffmpeg`，并且可以在终端直接调用。
   - Ubuntu/Debian: `sudo apt install ffmpeg`
   - MacOS: `brew install ffmpeg`
2. **`agent-browser` (OpenClaw Skill)**：必须安装 [Agent Browser](https://github.com/openclaw/agent-browser) 浏览器自动化组件。流水线的第三阶段（自动发版）强依赖此 Skill 来绕过平台反爬验证及操作复杂 DOM。
3. **Python 3.x**：用于运行调度脚本（环境自带即可）。

---

## 🌟 核心特性 (Features)

- **🧠 记忆与去重过滤**：内置历史状态查询脚本，自动比对往期播客内容，确保每天播报的都是新鲜资讯，拒绝陈年老梗。
- **🗣️ 灵活的 TTS 引擎集成**：原生支持火山引擎（豆包）大模型语音，同时兼容免费且低 Token 消耗的 Edge-TTS，支持文本分块处理，防超时断联。
- **🎛️ 极低内存混音架构**：通过原生的 `ffmpeg` 脚本流式拼接音频碎片，支持自定义 BGM 及淡出效果，树莓派或小内存 VPS 也能轻松跑满全流程。
- **🌐 拟人化自动发布**：基于 `agent-browser` 驱动的无头浏览器自动化，复用本地持久化 Profile，解决平台（如喜马拉雅等）复杂的动态 DOM 和防爬虫拦截。
- **🛡️ 生产级容错与状态机**：自带 `state_manager.py`，记录每个子阶段（Content -> TTS -> Mix -> Upload）的状态。断点可续传，遇错可重试，包含每日缓存一键清理功能。

---

## 📦 安装 (Installation)

1. 确保满足上述所有依赖要求（尤其检查 `ffmpeg` 和 `agent-browser`）。
2. 下载本仓库的 `podcast-automation.skill` 文件。
3. 将 `.skill` 文件放置于 OpenClaw 的 workspace 中并加载该 Skill。

---

## 🚀 快速开始 (Quick Start)

通过 OpenClaw 对 Agent 发送指令即可快速建站。详细步骤如下：

### 1. 初始化项目脚手架
告诉你的 Agent：“使用 podcast-automation skill，在 `/root/.../my_podcast` 初始化一个新播客项目。”
Agent 将自动为你生成标准化目录（`configs/`, `data/`, `logs/`, `scripts/`）并拷贝所需的 SOP 模板。

### 2. 注入你的灵魂 (配置 SOP)
进入 `configs/` 文件夹，根据你的需求修改以下配置文件中的占位符（如 `[播客名称]`、`[YOUR_PROJECT_ROOT]`）：
- **`part1_news.md`**：设定你的主播人设（如“毒舌科技博主”、“温和助眠读物”）以及新闻信息源偏好。
- **`part3_upload.md`**：配置你的发布平台（默认提供了喜马拉雅的参考，你可以修改点击的 `ref` 适配 小宇宙、Spotify 或 Apple Podcasts）。

### 3. 配置声音与 BGM
- 编辑 `configs/env.json`，填入你的 TTS API Key（支持豆包、Edge 等）。
- 将一首适合的背景音乐命名为 `bgm.mp3` 并放入 `configs/` 目录下。

### 4. 固化登录凭证
为了让 Agent 能够绕过扫码和验证码，你需要先手动运行一次浏览器以保存 Cookie：
```bash
agent-browser --profile /你的项目路径/data/browser_profile open https://你的发布平台网址.com
```
手动登录一次后，后续自动化任务将直接复用该免密状态。

### 5. 设定 Cron 定时任务
在 OpenClaw 中配置三个独立的定时任务，让流水线依次转动：
- `06:00` 执行：**Part 1**（情报搜集与写稿）
- `06:20` 执行：**Part 2**（语音合成与流式混音）
- `06:40` 执行：**Part 3**（自动化上传与发布）

*（注：若中间某环节报错，状态机会将其拦截并在日志中提示，你可以随时修正后要求 Agent 重新执行该步骤）*

---

## 📂 项目结构解析 (Architecture)

当初始化完成后，你的项目目录将如下所示：

```text
my_podcast/
├── configs/               # 核心执行引擎 (SOP)
│   ├── MASTER_SOP.md      # 全局路由指令
│   ├── env.json           # API与环境配置
│   ├── part1_news.md      # [第一部分] 搜集与写稿
│   ├── part2_tts_mix.md   # [第二部分] 语音合成与混音
│   └── part3_upload.md    # [第三部分] 浏览器自动化发版
├── scripts/               # 核心逻辑底座
│   ├── state_manager.py   # 全局状态机 (success/failed/waiting)
│   ├── reset_daily.py     # 每日缓存一键清理工具
│   ├── stage2_tts.py      # TTS 并发分块调度
│   ├── stage3_mix.sh      # ffmpeg 内存安全混音脚本
│   └── news_filter.py     # 历史记录去重钩子
├── data/                  # 运行时数据存储
│   ├── audio_chunks/      # 存放 TTS 碎片 (混音成功后自动销毁)
│   ├── audio_exports/     # 存放最终带 BGM 的成品 MP3
│   ├── browser_profile/   # 浏览器持久化 Cookie 和配置
│   └── [md_files, summary_files, title_files] # 文稿、简介与标题
└── logs/
    └── daily/             # 记录每日流水线的 JSON 状态
```

## 🤝 贡献与二次开发 (Contributing)

本流水线设计极其松耦合。你可以：
- **更换文稿生成器**：修改 `part1_news.md`，从抓取新闻改为抓取财报、Reddit 帖子或天气预报。
- **接入其他 TTS**：只需在 `stage2_tts.py` 中增加对应的 API 调用分支。
- **多平台分发**：复制多个 `part3_upload.md`，并在 Cron 中让 Agent 依次打开不同的平台页面。

欢迎提交 PR 或在 Issue 区分享你的专属播客配置思路！

## 📄 License
MIT License
