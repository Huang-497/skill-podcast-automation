import os
PROJECT_ROOT = os.environ.get("PODCAST_ROOT", os.getcwd())
import json
import os
import sys
from datetime import datetime

class StateManager:
    def __init__(self, date_str=None):
        if not date_str:
            date_str = datetime.now().strftime("%Y-%m-%d")
        self.date_str = date_str
        self.log_root = os.path.join(PROJECT_ROOT, "logs")
        self.daily_log_dir = os.path.join(self.log_root, "daily")
        self.state_file = os.path.join(self.daily_log_dir, f"{self.date_str}_state.json")
        self.lock_file = os.path.join(self.log_root, ".lock")
        
        # 更新为全新的四个阶段
        self.default_state = {
            "date": self.date_str,
            "stage1_content": "pending",
            "stage2_tts": "waiting",
            "stage3_mix": "waiting",
            "stage4_upload": "waiting",
            "logs": []
        }
        self.load_state()

    def acquire_lock(self):
        if os.path.exists(self.lock_file):
            print(f"🚨 [Error] 发现进程锁文件 {self.lock_file}。说明上一个任务可能卡死或正在运行。禁止并发执行。")
            sys.exit(1)
        with open(self.lock_file, "w") as f:
            f.write(f"Locked at {datetime.now().isoformat()}")

    def release_lock(self):
        if os.path.exists(self.lock_file):
            os.remove(self.lock_file)

    def load_state(self):
        if not os.path.exists(self.daily_log_dir):
            os.makedirs(self.daily_log_dir)
        if os.path.exists(self.state_file):
            with open(self.state_file, "r") as f:
                self.state = json.load(f)
        else:
            self.state = self.default_state
            self.save_state()

    def save_state(self):
        with open(self.state_file, "w") as f:
            json.dump(self.state, f, indent=2, ensure_ascii=False)


    def validate_stage_success(self, stage):
        data_dir = os.path.join(PROJECT_ROOT, "data")
        if stage == "stage1_content":
            md_path = os.path.join(data_dir, "md_files", f"{self.date_str}.md")
            txt_path = os.path.join(data_dir, "title_files", f"{self.date_str}.txt")
            if not os.path.exists(md_path) or os.path.getsize(md_path) == 0:
                self.log(f"🚨 [Validate Error] 找不到阶段输出文件或文件为空: {md_path}")
                return False
            if not os.path.exists(txt_path) or os.path.getsize(txt_path) == 0:
                self.log(f"🚨 [Validate Error] 找不到阶段输出文件或文件为空: {txt_path}")
                return False
        elif stage == "stage2_tts":
            list_path = os.path.join(data_dir, "audio_chunks", f"{self.date_str}_list.txt")
            if not os.path.exists(list_path) or os.path.getsize(list_path) == 0:
                self.log(f"🚨 [Validate Error] 找不到阶段输出文件或文件为空: {list_path}")
                return False
        elif stage == "stage3_mix":
            exports_dir = os.path.join(data_dir, "audio_exports")
            if os.path.exists(exports_dir):
                files = [f for f in os.listdir(exports_dir) if f.endswith(".mp3")]
                if not files:
                    self.log(f"🚨 [Validate Error] 找不到阶段输出音频文件在 {exports_dir}")
                    return False
            else:
                self.log(f"🚨 [Validate Error] 找不到导出目录 {exports_dir}")
                return False
        return True

    def set_status(self, stage, status):
        """设置某阶段状态: pending, success, failed, waiting"""
        if stage in self.state:
            if status == "success":
                if not self.validate_stage_success(stage):
                    self.log(f"🚨 [Validate Error] {stage} 文件校验失败，强制将状态反转为 failed")
                    status = "failed"
            self.state[stage] = status
            self.log(f"Stage '{stage}' status changed to: {status}")
            self.save_state()

    def log(self, message):
        """追加日志"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.state["logs"].append(log_entry)
        self.save_state()
        # 顺便写到全局流水线日志里
        with open(os.path.join(self.log_root, "pipeline.log"), "a") as f:
            f.write(log_entry + "\n")
        print(log_entry)

    def check_prerequisite(self, stage):
        """检查前置阶段是否已 success"""
        stages_order = [
            "stage1_content", "stage2_tts", 
            "stage3_mix", "stage4_upload"
        ]
        idx = stages_order.index(stage)
        if idx == 0:
            return True
        prev_stage = stages_order[idx - 1]
        if self.state[prev_stage] != "success":
            print(f"🚨 [Error] 前置阶段 {prev_stage} 未完成 (当前状态: {self.state[prev_stage]})。拒绝执行 {stage}。")
            return False
        return True

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="State Manager")
    parser.add_argument("cmd", choices=["set", "log", "check"], help="Command to execute")
    parser.add_argument("stage", help="Target stage")
    parser.add_argument("msg_or_status", nargs="?", default="success", help="Status or Log message")
    parser.add_argument("--date", type=str, default=None, help="Target date (YYYY-MM-DD)")
    
    args = parser.parse_args()
    sm = StateManager(date_str=args.date)

    if args.cmd == "set":
        sm.set_status(args.stage, args.msg_or_status)
    elif args.cmd == "log":
        message = args.msg_or_status if args.msg_or_status != "success" else "No message"
        sm.log(f"[{args.stage}] {message}")
    elif args.cmd == "check":
        if not sm.check_prerequisite(args.stage):
            sys.exit(1)
        print("Prerequisite check passed.")