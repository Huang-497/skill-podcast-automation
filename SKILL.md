---
name: podcast-automation
description: Create and manage fully automated, daily AI-generated podcast pipelines. Use when a user wants to set up a pipeline to fetch news, write scripts, synthesize TTS, mix with BGM, and auto-publish to platforms like Ximalaya.
---

# Podcast Automation Workflow

This skill provides a complete, end-to-end framework for automating a daily podcast. It handles content generation, TTS (Text-to-Speech), audio mixing, and browser-based automated publishing.

## Overview

The pipeline is split into three parts, orchestrated by a global `MASTER_SOP.md` and state manager:
1. **Stage 1 (Content):** Fetches news, filters out previously covered topics (via history), and generates a structured script using LLM.
2. **Stage 2 & 3 (TTS & Mix):** Chunks text, synthesizes speech (using Doubao or Edge-TTS), and mixes the voice with a background track using `ffmpeg`.
3. **Stage 4 (Upload):** Uses `agent-browser` to upload the final audio, inject formatted shownotes, select the correct album, and publish.

## Setup Instructions

When a user requests to set up a new podcast automation pipeline:

1. **Create the Project Structure:**
   Create a new directory for the podcast (e.g., `/root/.openclaw/workspace/my_podcast/`) and set up the following folders:
   ```
   my_podcast/
   ├── configs/       # Will hold SOPs and config files
   ├── data/          # Will hold audio chunks, exports, and text files
   │   ├── audio_chunks/
   │   ├── audio_exports/
   │   ├── md_files/
   │   ├── summary_files/
   │   └── title_files/
   ├── logs/          # Will hold daily state logs
   │   └── daily/
   └── scripts/       # Will hold the automation scripts
   ```

2. **Copy Assets:**
   Copy the contents from this skill's `assets/` to the new project directory.
   - Copy `assets/scripts/*` to `my_podcast/scripts/`
   - Copy `assets/templates/*` to `my_podcast/configs/`
   - Ensure the `.sh` and `.py` scripts have execution permissions.

3. **Customize Configs & Prompts (Crucial Step):**
   The templates in `configs/` contain placeholders like `[YOUR_PROJECT_ROOT]`, `[播客名称]`, and `[主播名称]`. Replace these with the user's specific details!
   - **`configs/part1_news.md`**: Customize the "Identity/Persona" (主播身份) and "Topics" (新闻偏好/配比) to fit the user's desired podcast theme.
   - **`configs/part3_upload.md`**: Update the browser profile paths. Modify the exact snapshot `ref` strategies for the album selection and "AI-generated" checkbox based on the specific platform (Ximalaya, etc.). Remind the user they may need to run `agent-browser` manually once to establish login cookies in their specific `browser_profile` directory.

4. **Environment Variables & TTS Config:**
   Create a `configs/env.json` with the preferred TTS configuration. Example:
   ```json
   {
     "PRIMARY_TTS": "EDGE",
     "TTS_CONFIGS": {
       "EDGE": {
         "VOICE": "zh-CN-YunxiNeural",
         "RATE": "+0%"
       }
     },
     "BGM_PATH": "[YOUR_PROJECT_ROOT]/configs/bgm.mp3",
     "PROJECT_ROOT": "[YOUR_PROJECT_ROOT]"
   }
   ```

5. **Schedule the Cron Jobs:**
   Set up 3 separate cron jobs in OpenClaw to run the parts sequentially (e.g., Part 1 at 06:00, Part 2 at 06:20, Part 3 at 06:40). Each cron job should route the agent to follow the respective `configs/partX.md` SOP.

## Error Handling & Resuming

The `state_manager.py` tracks the daily pipeline state in `logs/daily/YYYY-MM-DD_state.json`.
- If a stage fails, it will be marked as `failed`. You can manually fix the issue and use `python3 scripts/state_manager.py set <stage_name> success` to bypass or reset.
- To completely reset a day's cache and start over, use `python3 scripts/reset_daily.py --date YYYY-MM-DD`.

## Execution

When executing steps for the user:
- Export `PODCAST_ROOT` to the absolute path of the project folder so the scripts know where to operate.
- Always run scripts from within the project directory.
