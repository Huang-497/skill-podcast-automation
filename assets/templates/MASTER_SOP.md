## 项目结构全景图
[YOUR_PROJECT_ROOT]/
├── configs/               # 核心执行引擎 (SOP)
│   ├── MASTER_SOP.md      # 全局路由 (本文档)
│   ├── env.json           # API与环境配置
│   ├── part1_news.md      # [第一部分] 情报搜集与文稿生成 (原 prompt_news.md)
│   ├── part2_tts_mix.md   # [第二部分] 语音合成与混音产出 (新增)
│   └── part3_upload.md    # [第三部分] 自动化发布流 (原 upload_sop.md)
├── scripts/               # 核心逻辑脚本 (如 state_manager.py, news_filter.py 等)
├── data/                  # 数据沉淀区 (包含文本、摘要、语音块和最终成品)
└── logs/                  # 运行日志、状态锁与日期锚点 (.target_date)

## 🚦 执行指令路由规则 (Agent 绝对准则)

当你收到主人的任何执行任务指令时，你**严禁**依靠自身幻觉或记忆去执行。你必须严格按照以下路由，去读取对应的专用 SOP，然后再开始工作：

* **如果指令是【执行第一部分 / Part 1 / 抓取新闻】**：
  👉 立即使用工具读取并严格遵循 `configs/part1_news.md` 进行文稿创作。
  
* **如果指令是【执行第二部分 / Part 2 / 语音混音】**：
  👉 立即使用工具读取并严格遵循 `configs/part2_tts_mix.md` 进行音频生产。
  
* **如果指令是【执行第三部分 / Part 3 / 自动上传发布】**：
  👉 立即使用工具读取并严格遵循 `configs/part3_upload.md` 进行浏览器分发操作。

* **如果指令是【清理缓存 / reset / 重置状态】**：
  👉 执行脚本，如果没指定时间默认就是今天 `scripts/reset_daily.py --date YYYY-MM-DD`。