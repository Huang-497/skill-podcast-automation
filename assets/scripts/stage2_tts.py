import os
PROJECT_ROOT = os.environ.get("PODCAST_ROOT", os.getcwd())
import os
import sys
import hashlib
import json
from datetime import datetime
import re
import requests
import base64
import asyncio
import uuid

# 加载状态机与内存优化
sys.path.append(os.path.join(PROJECT_ROOT, "scripts"))
from state_manager import StateManager
from memory_optimizer import MemoryOptimizer

def get_md5(text):
    return hashlib.md5(text.encode('utf-8')).hexdigest()

def clean_and_chunk_text(raw_markdown, max_chars=250):
    clean_text = re.sub(r'#|\*|`|>|\[|\]|\(|\)', '', raw_markdown)
    sentences = re.split(r'(?<=[。！？；\n])', clean_text)
    chunks = []
    current_chunk = ""
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence: continue
        if len(current_chunk) + len(sentence) <= max_chars:
            current_chunk += sentence
        else:
            chunks.append(current_chunk)
            current_chunk = sentence
    if current_chunk: chunks.append(current_chunk)
    return chunks

async def synthesize_edge(text, chunk_hash, config):
    import edge_tts
    edge_cfg = config.get("TTS_CONFIGS", {}).get("EDGE", {})
    VOICE = edge_cfg.get("VOICE", "zh-CN-YunxiNeural")
    RATE = edge_cfg.get("RATE", "+0%")
    out_path = os.path.join(PROJECT_ROOT, "data", "audio_chunks", f"{chunk_hash}.mp3")
    communicate = edge_tts.Communicate(text, VOICE, rate=RATE)
    await communicate.save(out_path)
    return out_path

def synthesize_doubao(text, chunk_hash, config):
    db_cfg = config.get("TTS_CONFIGS", {}).get("DOUBAO", {})
    APP_ID = db_cfg.get("APP_ID")
    ACCESS_KEY = db_cfg.get("ACCESS_KEY")
    SPEAKER_ID = db_cfg.get("SPEAKER_ID")
    url = "https://openspeech.bytedance.com/api/v3/tts/unidirectional"
    headers = {
        "X-Api-App-Id": APP_ID,
        "X-Api-Access-Key": ACCESS_KEY,
        "X-Api-Resource-Id": "seed-tts-2.0",
        "X-Api-Request-Id": str(uuid.uuid4()),
        "Content-Type": "application/json"
    }
    payload = {
        "user": {"uid": "podcast_auto_gen"},
        "req_params": {
            "text": text,
            "speaker": SPEAKER_ID,
            "model": "seed-tts-2.0-expressive",
            "audio_params": {"format": "mp3", "sample_rate": 24000, "speech_rate": 0}
        }
    }
    resp = requests.post(url, json=payload, headers=headers, stream=True)
    if resp.status_code != 200:
        raise Exception(f"Doubao TTS Error: {resp.text}")
    
    out_path = os.path.join(PROJECT_ROOT, "data", "audio_chunks", f"{chunk_hash}.mp3")
    with open(out_path, "wb") as f:
        for line in resp.iter_lines():
            if line:
                data = json.loads(line.decode('utf-8'))
                audio_b64 = data.get("data") or data.get("audio")
                if audio_b64: f.write(base64.b64decode(audio_b64))
    return out_path

def synthesize_mimo(text, chunk_hash, config):
    mimo_cfg = config.get("TTS_CONFIGS", {}).get("MIMO", {})
    api_key = mimo_cfg.get("API_KEY")
    prompt = mimo_cfg.get("PROMPT")
    voice = mimo_cfg.get("VOICE", "mimo_default")
    
    url = "https://api.xiaomimimo.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "mimo-v2-tts",
        "messages": [{"role": "user", "content": prompt}, {"role": "assistant", "content": text}],
        "audio": {
            "format": "mp3",
            "voice": voice,
            "speed": float(mimo_cfg.get("SPEED", 1.0)),
            "volume": float(mimo_cfg.get("VOLUME", 1.0))
        }
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=30)
    if resp.status_code == 200:
        data = resp.json()
        audio_b64 = data["choices"][0]["message"].get("audio", {}).get("data", "")
        if audio_b64:
            out_path = os.path.join(PROJECT_ROOT, "data", "audio_chunks", f"{chunk_hash}.mp3")
            with open(out_path, "wb") as f:
                f.write(base64.b64decode(audio_b64))
            return out_path
    raise Exception(f"MiMo TTS Error: {resp.text}")

def synthesize_audio(text, chunk_hash, config, sm=None):
    primary = config.get("PRIMARY_TTS", "DOUBAO")
    fallbacks = config.get("FALLBACK_ORDER", ["MIMO", "EDGE"])
    
    execution_queue = [primary]
    for engine in fallbacks:
        if engine not in execution_queue:
            execution_queue.append(engine)

    for tts_type in execution_queue:
        try:
            msg = f"正在尝试使用 {tts_type} 合成块 {chunk_hash}..."
            print(msg)
            if sm: sm.log(msg)
            
            if tts_type == "MIMO": return synthesize_mimo(text, chunk_hash, config)
            if tts_type == "DOUBAO": return synthesize_doubao(text, chunk_hash, config)
            if tts_type == "EDGE": return asyncio.run(synthesize_edge(text, chunk_hash, config))
        except Exception as e:
            err_msg = f"⚠️ {tts_type} 合成失败: {str(e)}"
            print(err_msg)
            if sm: sm.log(err_msg)
            
    raise Exception("所有 TTS 引擎均尝试失败。")

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", type=str, default=None)
    args = parser.parse_args()
    
    sm = StateManager(args.date)
    if not sm.check_prerequisite("stage2_tts"): sys.exit(1)
    if sm.state.get("stage2_tts") == "success":
        print("⏭️ Stage 2 已经是 success 状态，跳过重复执行。")
        sys.exit(0)

    sm.acquire_lock()
    try:
        MemoryOptimizer.prepare_stage("TTS Pipeline")
        sm.log("开始阶段 2: 文本分块与增量语音合成")
        
        with open(os.path.join(PROJECT_ROOT, "configs", "env.json"), "r") as f:
            config = json.load(f)
            
        md_file = os.path.join(PROJECT_ROOT, "data", "md_files", f"{sm.date_str}.md")
        with open(md_file, "r") as f: text = f.read()
            
        chunks = clean_and_chunk_text(text)
        chunk_hashes = [get_md5(c) for c in chunks]
            
        sm.set_status("stage2_tts", "pending")
        completed_files = []
        for i, (text_block, h) in enumerate(zip(chunks, chunk_hashes)):
            path = os.path.join(PROJECT_ROOT, "data", "audio_chunks", f"{h}.mp3")
            if os.path.exists(path) and os.path.getsize(path) > 0:
                completed_files.append(path)
            else:
                completed_files.append(synthesize_audio(text_block, h, config, sm))
                
        list_file = os.path.join(PROJECT_ROOT, "data", "audio_chunks", f"{sm.date_str}_list.txt")
        with open(list_file, "w") as f:
            for fp in completed_files: f.write(f"file '{fp}'\n")
                
        sm.set_status("stage2_tts", "success")
        sm.log("全部音频块已准备就绪")
    except Exception as e:
        sm.log(f"🚨 [Error] 执行失败: {str(e)}")
        sm.set_status("stage2_tts", "failed")
        sys.exit(1)
    finally:
        sm.release_lock()

if __name__ == "__main__":
    main()
