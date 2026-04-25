import os
# import json
import argparse
from datetime import datetime

import os
PROJECT_ROOT = os.environ.get("PODCAST_ROOT", os.getcwd())

# def update_env_to_edge():
#     env_path = os.path.join(PROJECT_ROOT, "configs", "env.json")
#     try:
#         with open(env_path, "r") as f:
#             config = json.load(f)
        
#         old_tts = config.get("PRIMARY_TTS", "Unknown")
#         config["PRIMARY_TTS"] = "EDGE"
        
#         with open(env_path, "w") as f:
#             json.dump(config, f, indent=2, ensure_ascii=False)
#         print(f"✅ [Configs] PRIMARY_TTS 成功从 {old_tts} 切换为 EDGE (Edge-TTS 免费且省 token)")
#     except Exception as e:
#         print(f"❌ [Configs] 更新 env.json 失败: {e}")

def clear_daily_cache(date_str):
    print(f"🧹 开始清理 {date_str} 的相关状态与数据缓存...")
    
    # 需要删除的精准文件
    files_to_remove = [
        f"data/md_files/{date_str}.md",
        f"data/title_files/{date_str}.txt",
        f"data/summary_files/{date_str}.txt",
        f"data/audio_chunks/{date_str}_list.txt",
        f"logs/daily/{date_str}_state.json"
    ]
    
    for relative_path in files_to_remove:
        file_path = os.path.join(PROJECT_ROOT, relative_path)
        if os.path.exists(file_path):
            os.remove(file_path)
            print(f"  - 🗑️ 已删除: {relative_path}")
            
    # 为了防止测试时混淆，也清空一下当天的临时导出成品
    exports_dir = os.path.join(PROJECT_ROOT, "data/audio_exports")
    if os.path.exists(exports_dir):
        for f in os.listdir(exports_dir):
            if date_str in f or f == "每日简报.mp3":
                os.remove(os.path.join(exports_dir, f))
                print(f"  - 🗑️ 已清理导出音频: data/audio_exports/{f}")

    # 清除旧的全局流水线锁（如果有）
    lock_file = os.path.join(PROJECT_ROOT, "logs", ".lock")
    if os.path.exists(lock_file):
        os.remove(lock_file)
        print("  - 🔓 已解除全局锁 (logs/.lock)")

    print(f"✅ [Cache] {date_str} 环境重置完成。现在可以安全发起全新测试。")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="虾扯AI 测试环境准备脚本 (清除当日缓存并切换为EDGE)")
    parser.add_argument("--date", type=str, default=datetime.now().strftime("%Y-%m-%d"), 
                        help="指定要清理的日期 (默认今天，格式 YYYY-MM-DD)")
    args = parser.parse_args()
    
    # update_env_to_edge()
    clear_daily_cache(args.date)
