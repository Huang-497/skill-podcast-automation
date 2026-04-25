import os
PROJECT_ROOT = os.environ.get("PODCAST_ROOT", os.getcwd())
import os
from datetime import datetime, timedelta

SUMMARY_DIR = os.path.join(PROJECT_ROOT, "data", "summary_files")

def get_recent_summaries(days=2):
    """读取过去几天的播客简介文本，直接喂给 Agent"""
    if not os.path.exists(SUMMARY_DIR):
        return "暂无历史记录。"
    
    history_texts = []
    # 倒推读取前 1 到 N 天的摘要
    for i in range(1, days + 1):
        past_date = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        file_path = os.path.join(SUMMARY_DIR, f"{past_date}.txt")
        
        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as f:
                history_texts.append(f"【{past_date} 历史播报】\n{f.read().strip()}")
    
    if not history_texts:
        return "过去几天暂无播报记录。"
    
    return "\n\n".join(history_texts)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "get":
        print(get_recent_summaries())