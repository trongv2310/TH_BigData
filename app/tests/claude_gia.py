"""Lệnh giả thay cho Claude Code CLI khi test trợ lý: đọc câu hỏi từ stdin, in stream-json như `claude -p`."""
import json
import sys
import time

mode = sys.argv[1] if len(sys.argv) > 1 else "ok"
prompt = sys.stdin.buffer.read().decode("utf-8")
if mode == "loi":
    sys.exit(3)


def say(event):
    sys.stdout.buffer.write((json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


say({"type": "system", "subtype": "init", "tools": [], "model": sys.argv[2] if len(sys.argv) > 2 else ""})
if mode == "cham":
    time.sleep(30)
for piece in ["**P95** là ", "mức cao ", "bất thường." + (" [có ngữ cảnh]" if "<tai_lieu>" in prompt else "")]:
    say({"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": piece}}})
say({"type": "result", "subtype": "success", "is_error": False, "result": "**P95** là mức cao bất thường."})
