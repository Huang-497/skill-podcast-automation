# 🎙️ 第二部分：语音合成与混音执行 SOP (Part 2)

## 📅 步骤 0：读取全局目标日期与前置检查
1. **日期感知**：
   - 如果给出了明确的指定日期，则记录日期（如 `2026-04-14`），标记为 `TARGET_DATE`。
2. **前置状态检查**：执行命令验证第一部分是否成功：
   - 有日期：`python3 scripts/state_manager.py check stage2_tts --date "TARGET_DATE"`
   - 无日期：`python3 scripts/state_manager.py check stage2_tts`
3. **【🚨 状态检查自愈逻辑】**：
   - 若返回 `Prerequisite check passed`，继续执行步骤 1。
   - 若返回提示“前置阶段 stage1_content 未完成”或报错退出：
     - **你必须立刻中止当前流程**。
     - **重新读取并严格遵循 `configs/part1_news.md`，执行【第一部分：情报搜集与文稿生成】**。
     - 确认第一部分完全成功并记录日志后，**重新回到本文件（Part 2）的步骤 0 开始执行**。

## ⚙️ 步骤 1：触发增量语音合成 (Stage 2)
1. 执行以下命令，脚本会自动处理分块、TTS 并将状态设为 success：
   - 有日期：`python3 scripts/stage2_tts.py --date "TARGET_DATE"`
   - 无日期：`python3 scripts/stage2_tts.py`
2. **【♻️ 容错与重试机制】**：
   - 若控制台输出包含“全部音频块已准备就绪”，进入步骤 2。
   - 若脚本报错退出或返回 `failed`：
     - **重新执行**上述 TTS 触发命令（最多允许重试 3 次）。若 3 次均失败，则中止任务并向主人报错。

## 🎛️ 步骤 2：触发降维流式混音 (Stage 3)
1. 执行以下命令，脚本会自动验证 Stage 2 状态并产出成品：
   - 有日期：`bash scripts/stage3_mix.sh "TARGET_DATE"`
   - 无日期：`bash scripts/stage3_mix.sh`
2. **【♻️ 容错与重试机制】**：
   - 若执行完毕后，检查输出包含“成品混音完成”，进入步骤 3。
   - 若脚本报错退出或返回 `failed`：
     - **重新执行**上述混音触发命令（最多允许重试 3 次）。若 3 次均失败，则中止任务并向主人报错。

## 🏁 步骤 3：阶段性日志存证
手动执行一条日志记录，标志 Part 2 闭环：
- 有日期：`python3 scripts/state_manager.py log stage3_mix "Agent确认第二部分(TTS+混音)全链路执行完毕" --date "TARGET_DATE"`
- 无日期：`python3 scripts/state_manager.py log stage3_mix "Agent确认第二部分(TTS+混音)全链路执行完毕"`