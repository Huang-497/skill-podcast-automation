#!/bin/bash
# 阶段 3：使用 FFmpeg 极低内存混音与自动化清理

DIR=PROJECT_ROOT + ""
DATE=${1:-$(TZ='Asia/Shanghai' date +%Y-%m-%d)}
LIST_FILE="${DIR}/data/audio_chunks/${DATE}_list.txt"
RAW_OUT="${DIR}/data/audio_exports/${DATE}_raw.mp3"
TITLE_FILE="${DIR}/data/title_files/${DATE}.txt"
BGM="${DIR}/configs/3amWestEnd.mp3"

echo "[Stage 3] 开始低内存混音，目标日期: $DATE ..."

# 前置检查
python3 ${DIR}/scripts/state_manager.py check stage3_mix --date "$DATE" || exit 1

if [ ! -f "$LIST_FILE" ]; then
    echo "🚨 [Error] 找不到 $LIST_FILE，阶段 2 未完成？"
    exit 1
fi

# 获取播客标题（如果文件不存在则默认用日期）
if [ -f "$TITLE_FILE" ]; then
    TITLE=$(cat "$TITLE_FILE")
else
    TITLE="${DATE}_每日简报"
fi
FINAL_OUT="${DIR}/data/audio_exports/${TITLE}.mp3"

# ================= 内存优化策略 =================
# 1. 强制清理系统缓存 (释放 PageCache, dentries, inodes)
echo "🧹 释放系统内存缓存..."
sync; echo 3 > /proc/sys/vm/drop_caches

# 2. 杀掉可能残留的幽灵浏览器进程 (确保给 ffmpeg 腾出完整物理内存)
echo "🧹 清理可能残留的无头浏览器..."
pkill -9 chrome || true
pkill -9 agent-browser || true

# 打印一下当前的可用内存和 swap
echo "📊 当前可用内存状态："
free -h
# ================================================

echo "1. 拼接人声碎片..."
ffmpeg -f concat -safe 0 -i "$LIST_FILE" -c copy "$RAW_OUT" -y

if [ $? -ne 0 ]; then
    echo "🚨 [Error] FFmpeg concat 失败！"
    exit 1
fi
echo "✅ 纯人声已生成: $RAW_OUT"

echo "2. 混合 BGM ($BGM) 导出..."
if [ -f "$BGM" ]; then
    # 动态计算：使用 ffprobe 获取纯人声的实际总时长（秒）
    RAW_DUR=$(ffprobe -i "$RAW_OUT" -show_entries format=duration -v quiet -of csv="p=0")
    
    # 将浮点数时长向下取整
    RAW_DUR_INT=${RAW_DUR%.*}
    
    # 计算淡出开始的时间（总时长减去3秒）
    FADE_START=$((RAW_DUR_INT - 3))
    
    # 安全兜底：如果音频特别短（不到3秒），就不淡出了
    if [ "$FADE_START" -lt 0 ]; then FADE_START=0; fi

    echo "📊 人声总时长: ${RAW_DUR_INT}秒，BGM将在第 ${FADE_START}秒 开始淡出..."

    # 混音：将之前的 st=180 替换为变量 st=${FADE_START}
    ffmpeg -i "$RAW_OUT" -stream_loop -1 -i "$BGM" -filter_complex \
        "[1:a]volume=-14dB,afade=t=in:ss=0:d=2,afade=t=out:st=${FADE_START}:d=3[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=3,pan=mono|c0=c0+c1" \
        -b:a 128k "$FINAL_OUT" -y

    if [ $? -eq 0 ]; then
        python3 ${DIR}/scripts/state_manager.py set stage3_mix success --date "$DATE"
        echo "✅ 成品混音完成: $FINAL_OUT"
		# 👇 [极致清理] 删除 raw 文件，并清空当天的碎片
        rm -f "$RAW_OUT"
        rm -f ${DIR}/data/audio_chunks/*.mp3
		rm -f ${DIR}/data/audio_chunks/*_list.txt
        echo "🧹 已自动清理过渡态文件与 TTS 音频碎片！"
    else
        python3 ${DIR}/scripts/state_manager.py set stage3_mix failed --date "$DATE"
        exit 1
    fi
else
    echo "⚠️ 未找到 BGM，直接转存为单声道成品..."
    ffmpeg -i "$RAW_OUT" -ac 1 -b:a 128k "$FINAL_OUT" -y
    if [ $? -eq 0 ]; then
        python3 ${DIR}/scripts/state_manager.py set stage3_mix success --date "$DATE"
		# 👇 [极致清理] 删除 raw 文件，并清空当天的碎片
        rm -f "$RAW_OUT"
        rm -f ${DIR}/data/audio_chunks/*.mp3
		rm -f ${DIR}/data/audio_chunks/*_list.txt
        echo "🧹 已自动清理过渡态文件与 TTS 音频碎片！"
    else
        python3 ${DIR}/scripts/state_manager.py set stage3_mix failed --date "$DATE"
        exit 1
    fi
fi
