# 🎙️ 第三部分：自动化发布校验与上传 SOP (Part 3)

## 前言与经验教训 (Learnings 必读)
1. **隐藏的文件上传框**: 遇到复杂的自定义上传按钮时，直接寻找 `input[type="file"]` 并使用 `agent-browser upload` 是最稳妥的方案。
2. **多端互踢风险**: 喜马拉雅检测到网页端异地登录极易掉 Cookie。上传操作**必须携带持久化配置** `--profile [YOUR_PROJECT_ROOT]/data/browser_profile`，以防止进程重启导致 Cookie 丢失。
3. **前端异步组件障眼法**: 专辑选择下拉菜单是动态 DOM，使用原生 `click` 可能会由于延迟或不可见导致报错，建议结合 `agent-browser eval` 执行 JavaScript `textContent.includes` 进行精确点击。

## 📅 前置准备与数据加载 (严禁跳过)
1. **核心内存防崩操作**：在启动 `agent-browser` 之前，必须先运行终端命令 `sync; echo 3 > /proc/sys/vm/drop_caches` 并确保杀死残留浏览器 (`pkill -9 chrome && pkill -9 agent-browser`)。
2. **日期感知**：
   - 如果指定了具体日期（如 2026-04-14），请记录为 `TARGET_DATE`，并在后续步骤中使用此日期。
   - 如果提示不存在或为空，请使用当前的中国标准时间作为 `TARGET_DATE`，格式为YYYY-MM-DD。
3. **前置状态检查**：执行 `python3 scripts/state_manager.py check stage4_upload --date "TARGET_DATE"` （若无日期则不加 `--date` 参数）。仅在返回 `Prerequisite check passed` 时继续，否则立即中止并报错。
4. **加载今日元数据**：
   - 执行 `cat data/title_files/[TARGET_DATE].txt`，获取今日音频的绝对标题。
   - 执行 `cat data/summary_files/[TARGET_DATE].txt`，获取今日的音频摘要文本。

## 流程执行

### 第一步：登录态强校验 (防掉签防虚假发布)
1. 访问直接上传页：`agent-browser --profile [YOUR_PROJECT_ROOT]/data/browser_profile open https://www.ximalaya.com/reform-upload/page/webCenter/upload`
2. 等待页面加载：`agent-browser wait --load networkidle`
3. 若正常打开上传页面，则进入第二步，并调用状态机记录日志：`python3 scripts/state_manager.py log stage4_upload "登录态校验通过"` (记得带上 `--date "TARGET_DATE"` 参数)。

### 第二步：上传音频文件
1. 向底层的 `<input type="file">` 注入成品音频（注意替换下面的标题为你刚刚读取到的真实标题）：
   `agent-browser --profile [YOUR_PROJECT_ROOT]/data/browser_profile upload "input[type=file]" "[YOUR_PROJECT_ROOT]/data/audio_exports/[你获取到的真实标题].mp3"`
2. 休眠等待至少 5-8 秒，让进度条跑到 100%。

### 第三步：填写表单元数据 (规避前端组件限制)
1. **选择专辑（精确 ref 方案）**
   album 下拉弹窗打开后，喜马拉雅会生成独立的专辑选项按钮，
   每个按钮有独立 ref，且每次打开页面 ref 可能会变。
   禁止使用 textContent 模糊匹配，必须通过 snapshot 枚举。
   a. 执行 agent-browser snapshot -i，在输出中找到"选择专辑"按钮的 ref（如 @e15），记录下来。
   b. 点击专辑按钮：agent-browser click @{ref}（替换为实际 ref）
   c. 等待弹窗挂载：sleep 3
   d. 再次执行 agent-browser snapshot -i，从弹窗列表中找到"选择[播客名称]"对应的精确按钮 ref（如 @e30）。
   - 注意：此时页面新增了专辑选项按钮，每个按钮都有独立 ref，切勿使用模糊匹配。
   e. 点击目标专辑：agent-browser click @{ref}（如 @e30）
   f. 验证：snapshot -i，确认"选择专辑"按钮文本已变为"[播客名称]"
2. **填写音频简介（KindEditor API + 同步方案）**
   - 喜马拉雅使用 KindEditor 富文本组件，直接修改 DOM 会导致状态不同步，必须通过编辑器实例 API 注入内容并显式执行 sync()。
   a. **向编辑器注入摘要并同步 (模板替换警告)**：
   下面的指令是一个模板，请将 `[此处替换为你真正读取到的摘要内容]` 替换为你刚才 `cat` 到的那行摘要文本。
   
   执行命令：
   `agent-browser --profile [YOUR_PROJECT_ROOT]/data/browser_profile eval "
   (function() {
       const summary = '[此处替换为你真正读取到的摘要内容]';
       if (window.KindEditor && window.KindEditor.instances && window.KindEditor.instances[0]) {
           window.KindEditor.instances[0].html(summary);
           window.KindEditor.instances[0].sync();
           return 'summary_ok';
       }
       throw 'KindEditor_not_found';
   })()
   "`
   b. 检查 eval 输出：
   - 返回 "summary_ok" → 写入成功，继续
   - 返回 "KindEditor_not_found" → 中止并报错："未找到 KindEditor 实例，可能页面加载异常"

3. **标记 AI 合成**：
   - 必须通过 snapshot -i 找到“是”单选按钮对应的精确引用（如 @e33），然后执行 agent-browser --profile [...] click @e33 进行精确勾选。

### 第四步：立即发布与存证
1. 提交发布：
   - 同样使用 JS 强命中提交按钮：`agent-browser --profile [YOUR_PROJECT_ROOT]/data/browser_profile eval "Array.from(document.querySelectorAll('button')).find(b => b.textContent.includes('确认发布')).click()"`
2. 闭环核实：
   - 等待 5-10 秒确保跳转：`agent-browser wait --load networkidle`
   - 检查 URL 或页面内容：使用 `agent-browser snapshot -i` 确认是否跳转回声音列表页（URL 包含 `webCenter/sound`），并检查页面是否存在今日播客标题。
3. 状态更新：
   - 运行状态更新指令完成闭环：`python3 scripts/state_manager.py set stage4_upload success --date "TARGET_DATE"` （如果没有日期则不加参数）。
   - 记录日志：“监测到页面跳转/列表更新，发布确认”。标志全链路今日闭环！