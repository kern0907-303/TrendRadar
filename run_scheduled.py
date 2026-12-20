"""Run TrendRadar with private, seven-day rotating logs."""
import datetime
import threading
import os
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parent
logs = root / "logs"
logs.mkdir(exist_ok=True, mode=0o700)
logs.chmod(0o700)
now = datetime.datetime.now().astimezone()
day = now.date().isoformat()
log_path = logs / f"run-{now.weekday()}.log"
header = f"日期 {day}\n"
for slot in logs.glob("run-[0-6].log"):
    try:
        with slot.open(encoding="utf-8") as old:
            first = old.readline().strip()
        if first.startswith("日期 "):
            age = (now.date() - datetime.date.fromisoformat(first[3:])).days
            if age >= 7:
                slot.write_text("", encoding="utf-8")
    except (ValueError, OSError):
        pass

try:
    with log_path.open(encoding="utf-8") as previous:
        same_day = previous.readline() == header
except FileNotFoundError:
    same_day = False

secret = os.environ.get("FEISHU_WEBHOOK_URL", "")
token = secret.rsplit("/", 1)[-1] if secret else ""

def redact(line):
    if secret:
        line = line.replace(secret, "[已遮蔽]")
    if token:
        line = line.replace(token, "[已遮蔽]")
    for key, value in os.environ.items():
        if len(value) >= 8 and re.search(r"SECRET|TOKEN|PASSWORD|API_KEY|WEBHOOK", key, re.I):
            line = line.replace(value, "[已遮蔽]")
    return re.sub(r"(?:https?://open\.feishu\.cn)?/open-apis/bot/v2/hook/[^\s/?]+", "[已遮蔽]", line, flags=re.I)

env = os.environ.copy()
env["BROWSER"] = "/usr/bin/true"
env["TRENDRADAR_SKIP_ROOT_INDEX"] = "1"
env["PYTHONDONTWRITEBYTECODE"] = "1"
with log_path.open("a" if same_day else "w", encoding="utf-8", buffering=1) as log:
    log_path.chmod(0o600)
    if not same_day:
        log.write(header)
    log.write(f"{now.isoformat()}｜開始\n")
    try:
        proc = subprocess.Popen(
            [sys.executable, "-u", "-m", "trendradar"], cwd=root, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace"
        )
        timed_out = threading.Event()
        def stop_on_timeout():
            timed_out.set()
            proc.kill()
        timer = threading.Timer(1200, stop_on_timeout)
        timer.start()
        failed = False
        try:
            for line in proc.stdout:
                if re.search(r"执行出错|程序运行错误|配置文件错误|未配置任何通知渠道|保存失败|发送失败|发送出错|失败: \[[^\]]+", line):
                    failed = True
                log.write(redact(line))
            code = proc.wait()
        finally:
            timer.cancel()
        if timed_out.is_set():
            log.write("執行超時\n")
            code = 1
        if failed and code == 0:
            code = 1
    except Exception as exc:
        log.write(redact(f"執行失敗 {exc}\n"))
        code = 1
    log.write(f"{datetime.datetime.now().astimezone().isoformat()}｜退出碼 {code}\n")
sys.exit(code)
