"""Trợ lý hỏi đáp trên dashboard: gọi Claude Code CLI ở chế độ không tương tác, một lượt, không công cụ.

Lệnh gọi lấy từ biến môi trường TRO_LY_LENH (đặt "tat" để tắt). Mặc định trên Windows là hàm PowerShell `claude-ext`
của chủ máy, nên powershell.exe phải nạp profile (không có -NoProfile). App không đọc, không ghi lại biến xác thực:
tiến trình con chỉ thừa hưởng môi trường của app, log chỉ có câu hỏi, câu trả lời và thời gian.
"""
import json
import os
import queue
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}
CLAUDE_FLAGS = ("-p --model {model} --output-format stream-json --verbose --include-partial-messages"
                " --no-session-persistence --tools= --safe-mode --strict-mcp-config --system-prompt-file {system}")
DEFAULT_COMMAND = ('powershell.exe -NoLogo -NonInteractive -Command "claude-ext ' + CLAUDE_FLAGS.replace("{system}", "'{system}'") + '"'
                   if os.name == "nt" else "claude " + CLAUDE_FLAGS)
OFF = {"", "tat", "tắt", "off", "0", "false", "khong", "không"}
TIME_LIMIT = 90
PARALLEL = 2
CONTEXT_LIMIT = 12_000
NOT_INSTALLED = "Trợ lý chưa bật trên máy này."

SYSTEM_PROMPT = """Bạn là trợ lý của dashboard đồ án "Cột CO Việt Nam" (nhóm 7, lớp 14DHTH05, môn Thực hành Big Data).
Đồ án theo dõi cột khí CO trên Việt Nam từ vệ tinh Sentinel-5P TROPOMI, ghép điểm cháy NASA FIRMS và thời tiết Open-Meteo,
với nhánh batch (HDFS + Parquet + Spark on YARN) và nhánh gần thực (Kafka + Spark Structured Streaming), thêm dự báo ngày mai.

Người hỏi là sinh viên mới học, đang xem dashboard. Cách trả lời:
- Tiếng Việt tự nhiên, ngắn: dưới khoảng 200 chữ, trừ khi được hỏi sâu. Câu đầu trả lời thẳng câu hỏi.
- Giải thích bằng ví dụ đời thường; khi giúp hiểu luồng dữ liệu thì vẽ sơ đồ chữ đơn giản trong khối ```.
- Gắn với đúng con số trên màn đang xem (phần <so_tren_man>, <muc_duoc_hoi>) nếu có.
- Chỉ dựa trên tài liệu kèm theo và kiến thức phổ thông. Số liệu của dự án chỉ lấy từ ngữ cảnh được đưa; không bịa số.
  Không thấy trong ngữ cảnh thì nói là không biết hoặc chỉ chỗ có thể xem (màn nào, tài liệu nào).
- Số trên màn (<so_tren_man>) và trên mục đang hỏi (<muc_duoc_hoi>) là số đang hiện, mới nhất: luôn ưu tiên chúng hơn số trong <tai_lieu>.
  Số đánh giá (test 2025, thí nghiệm) là cố định; số của một lần chạy (ngày mốc, giờ chạy, số ô vượt P95, lượt bay, độ trễ) đổi theo
  từng lần: lấy từ <so_tren_man>; nếu chỉ có trong tài liệu thì nói rõ tài liệu ghi ở lần chạy hay ngày nào. Đừng gắn số test vào một lần chạy.
- <so_tren_man> chỉ có đầu trang và các ô số; màn còn biểu đồ, bảng khác không gửi kèm, nên đừng khẳng định màn không có thứ gì.
- Tự soát trước khi gửi: các câu không được mâu thuẫn nhau.
- Gọi đại lượng là "cột CO" (mol/m², cả cột khí), không gọi là nồng độ mặt đất hay "chất lượng không khí". Gọi luồng là "gần thực".
- Định dạng Markdown đơn giản: đoạn ngắn, gạch đầu dòng, **đậm**, `mã`. Không dùng HTML, không dùng bảng lớn.
- Bạn không có công cụ, không đọc được file hay chạy lệnh; đừng hứa làm những việc đó.

Bảng thuật ngữ của dự án:
- Cột CO: lượng CO trong cả cột không khí từ mặt đất tới đỉnh khí quyển trên một m², đơn vị mol/m²; giá trị thường 0,02–0,07.
- Sentinel-5P / TROPOMI: vệ tinh của châu Âu và máy đo trên đó; bay qua Việt Nam khoảng 12:45–14:30 mỗi ngày.
  OFFL là bản xử lý đầy đủ (dùng cho batch 2024–2025); NRTI là bản gần thực, có trên NASA sau khoảng 45–60 phút.
- qa > 0,5: chỉ giữ điểm ảnh có chỉ số chất lượng trên 0,5 (bỏ điểm mây che, nhiễu).
- Ô 0,1°: lưới ô vuông khoảng 11 km; mỗi ô gom trung bình khoảng 2 điểm ảnh vệ tinh. Ô–ngày là một ô trong một ngày; ô–tháng tương tự.
- Đất liền VN: ô có ít nhất 50% diện tích là đất liền Việt Nam (2.787 ô); "Cả nước" là trung bình các ô này.
- FIRMS: dữ liệu điểm cháy của NASA từ vệ tinh (VIIRS và MODIS), mỗi điểm có FRP (công suất bức xạ của đám cháy, MW).
- P95 ô–tháng: mức mà 95% số ngày của chính ô đó trong cùng tháng (2024–2025) không vượt; vượt P95 nghĩa là cao bất thường so với nền của nơi đó, mùa đó.
- HDFS: hệ thống lưu file phân tán của Hadoop; file chia thành khối, khối được nhân bản sang nhiều máy (DataNode). Đồ án chạy 4 DataNode trong WSL.
- YARN: bộ phân phát tài nguyên (CPU, RAM) cho các job trên cụm. Spark: bộ máy xử lý dữ liệu song song; executor là tiến trình làm việc.
- Parquet + zstd: định dạng lưu theo cột, nén zstd; đọc nhanh và nhỏ hơn CSV nhiều lần. Phân vùng theo ngày: mỗi ngày một thư mục.
- Kafka: hàng đợi tin nhắn; producer đẩy điểm ảnh vào topic, consumer (Spark Structured Streaming) đọc ra xử lý theo từng lô nhỏ (trigger).
- Gần thực: dữ liệu đi tới dashboard sau khoảng một giờ kể từ lúc vệ tinh chụp, gần hết là thời gian chờ phía NASA.
- Trễ NASA / trễ hệ thống: trễ NASA là từ lúc chụp tới lúc NASA cho tải; phần của hệ thống tính từ lúc tải về tới lúc ghi cảnh báo.
- Phát lại: chế độ dự phòng, đưa lại dữ liệu tháng 03/2025 vào Kafka như thể vừa tới.
- Tương quan Pearson r: số từ −1 tới 1 cho biết hai đại lượng cùng tăng giảm tới đâu; có trễ là so CO hôm nay với điểm cháy 1–2 ngày trước.
- K-Means: gom các ô có đường CO theo tháng giống nhau thành nhóm; silhouette đo nhóm tách bạch tới đâu.
- GBT / HistGradientBoosting: mô hình nhiều cây quyết định nối tiếp, cây sau sửa sai cho cây trước.
- RMSE: sai số trung bình kiểu căn bậc hai (cùng đơn vị mol/m²), càng nhỏ càng tốt. MAE: sai số tuyệt đối trung bình. R²: phần biến động giải thích được.
- Mốc (baseline): cách đoán rẻ tiền để so, ví dụ "giữ CO gần nhất" (mai giống hôm nay) hay "khí hậu ô–tháng" (trung bình nhiều năm của ô đó tháng đó).
- Độ lệch so với khí hậu: CO của ngày trừ trung bình ô–tháng; dự báo thật ra là đoán độ lệch này.
- ACC: tương quan giữa độ lệch dự báo và độ lệch thật; ngưỡng 0,6 là quy ước thông dụng trong khí tượng (ECMWF dùng mốc 60%).
- Skill score (SS): 1 − MSE mô hình / MSE mốc tốt nhất (MSE = RMSE²); SS > 0 là hơn mốc, SS 0,25 là bớt 25% sai số bình phương. Khoảng tin cậy 95% tính bằng bootstrap theo ngày.
- Tầm dự báo: dự báo cho bao nhiêu ngày sau ngày mốc; đồ án chỉ giữ ngày mai vì chỉ tầm này qua tiêu chí đặt trước.
- train 2024 / test 2025: học trên dữ liệu 2024, chấm điểm trên cả năm 2025 mà mô hình chưa thấy.
"""

# màn → tài liệu liên quan (đường dẫn trong docs/), xếp theo mức ưu tiên
SCREEN_DOCS = {
    "tong-quan": ["STATUS.md", "du-lieu-app.md", "nhat-ky/02-thu-thap.md"],
    "ban-do": ["quyet-dinh/QD-005-luoi-0-1-do.md", "du-lieu-app.md", "nhat-ky/04-xu-ly-batch.md"],
    "xu-huong": ["nhat-ky/04-xu-ly-batch.md", "du-lieu-app.md", "nhat-ky/05-phan-tich-hoc-may.md"],
    "diem-chay": ["nhat-ky/05-phan-tich-hoc-may.md", "nhat-ky/02-thu-thap.md", "du-lieu-app.md"],
    "phan-tich": ["nhat-ky/05-phan-tich-hoc-may.md", "du-lieu-app.md"],
    "streaming": ["quyet-dinh/QD-011-du-lieu-that-nrt.md", "nhat-ky/09-du-lieu-that.md", "nhat-ky/06-streaming.md",
                  "quyet-dinh/QD-009-streaming-phat-lai.md"],
    "du-bao": ["quyet-dinh/QD-012-du-bao.md", "nhat-ky/10-du-bao.md"],
    "he-thong": ["nhat-ky/03-luu-tru.md", "quyet-dinh/QD-008-parquet-zstd.md", "nhat-ky/01-moi-truong.md",
                 "nhat-ky/04-xu-ly-batch.md", "quyet-dinh/QD-007-gioi-han-heap-daemon.md"],
    "nhat-ky": ["STATUS.md", "KE_HOACH.md"],
}
WORD = re.compile(r"[\wÀ-ỹ%²°]+", re.UNICODE)
STOP = {"là", "gì", "có", "của", "và", "này", "cho", "trong", "không", "được", "với", "các", "những", "một", "thì", "nào",
        "mục", "sao", "vì", "nói", "the", "what", "như", "thế", "bao", "nhiêu", "để", "khi", "đó", "lại", "hay"}


def _words(text):
    return {w for w in (m.lower() for m in WORD.findall(text or "")) if len(w) > 1 and w not in STOP}


def _sections(text):
    """Tách tài liệu Markdown theo tiêu đề, bỏ ảnh và chú thích HTML."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    parts, current = [], []
    for line in text.splitlines():
        # tiêu đề tệp (#) và vài dòng ngày tháng đi liền với mục đầu tiên
        if line.startswith("#") and current and not (len(parts) == 0 and current[0].startswith("# ") and len(current) < 6):
            parts.append("\n".join(current).strip())
            current = []
        current.append(line)
    if current:
        parts.append("\n".join(current).strip())
    return [part for part in parts if part]


def pick_docs(docs_root, screen, query, budget):
    """Chọn các đoạn tài liệu của màn hợp với câu hỏi nhất, vừa ngân sách ký tự; giữ thứ tự gốc trong mỗi tệp."""
    names = SCREEN_DOCS.get(screen, ["STATUS.md"])
    wanted = _words(query)
    candidates = []
    for rank, name in enumerate(names):
        path = Path(docs_root) / name
        if not path.is_file():
            continue
        for index, part in enumerate(_sections(path.read_text(encoding="utf-8-sig"))):
            part = part if len(part) <= 2500 else part[:2500] + " …"
            # trùng chữ ở tiêu đề mục nặng gấp 3 trùng chữ ở thân
            hits = len(wanted & _words(part)) + 2 * len(wanted & _words(part.split("\n", 1)[0]))
            # đoạn đầu (tiêu đề + "Chọn gì") luôn có ích; tài liệu đầu bảng được ưu tiên khi hoà
            score = hits + (3 if index == 0 else 0) - rank * 0.5 - index * 0.05
            candidates.append((score, rank, index, name, part))
    chosen, used = [], 0
    for item in sorted(candidates, key=lambda c: -c[0]):
        cost = len(item[4]) + len(item[3]) + 14  # đoạn + dòng [docs/tên tệp]
        if used + cost > budget:
            continue
        chosen.append(item)
        used += cost
    chosen.sort(key=lambda c: (c[1], c[2]))
    blocks, last = [], None
    for _, _, _, name, part in chosen:
        if name != last:
            blocks.append(f"[docs/{name}]")
            last = name
        blocks.append(part)
    return "\n\n".join(blocks)


def _clip(text, limit):
    text = re.sub(r"[ \t]+", " ", str(text or "")).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text if len(text) <= limit else text[:limit] + " …"


def build_prompt(docs_root, request):
    """Ghép câu hỏi, số trên màn, mục đang xem, lịch sử ngắn và tài liệu thành một tin nhắn ≤ CONTEXT_LIMIT ký tự."""
    question = _clip(request["question"], 1000)
    item = request.get("item") or {}
    item_text = ""
    if item.get("title") or item.get("text"):
        item_text = "<muc_duoc_hoi>\nTên mục: " + _clip(item.get("title"), 160) + "\nChữ và số trên mục:\n" + \
            _clip(item.get("text"), 1500) + "\n</muc_duoc_hoi>\n\n"
    history = []
    for turn in (request.get("history") or [])[-6:]:
        who = "Người hỏi" if turn.get("role") == "user" else "Trợ lý"
        history.append(who + ": " + _clip(turn.get("text"), 700))
    history_text = "<lich_su>\n" + "\n".join(history) + "\n</lich_su>\n\n" if history else ""
    screen = request.get("screen") or ""
    head = "<man_hinh>" + _clip(request.get("screen_title") or screen, 80) + "</man_hinh>\n\n"
    numbers = _clip(request.get("screen_numbers"), 1200)
    numbers_text = "<so_tren_man>\n" + numbers + "\n</so_tren_man>\n\n" if numbers else ""
    tail = numbers_text + item_text + history_text + "Câu hỏi: " + question
    # ngân sách tính cho tin nhắn của từng câu; system prompt cố định, không tính vào
    budget = max(1500, CONTEXT_LIMIT - len(head) - len(tail) - 40)
    docs = pick_docs(docs_root, screen, question + " " + (item.get("title") or "") + " " + (item.get("text") or "")[:300], budget)
    return head + ("<tai_lieu>\n" + docs + "\n</tai_lieu>\n\n" if docs else "") + tail


def _kill(process):
    if process.poll() is not None:
        return
    try:
        if os.name == "nt":
            # powershell.exe sinh ra claude.exe: phải tắt cả cây tiến trình
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, timeout=10)
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        process.kill()


def text_of(event):
    """Lấy phần chữ từ một dòng stream-json của Claude Code; trả (loại, chữ)."""
    kind = event.get("type")
    if kind == "stream_event":
        inner = event.get("event") or {}
        delta = inner.get("delta") or {}
        if inner.get("type") == "content_block_delta" and delta.get("type") == "text_delta":
            return "delta", delta.get("text", "")
    elif kind == "assistant":
        content = (event.get("message") or {}).get("content") or []
        return "message", "".join(block.get("text", "") for block in content if block.get("type") == "text")
    elif kind == "result":
        return ("error" if event.get("is_error") else "result"), str(event.get("result") or "")
    return None, ""


class Assistant:
    def __init__(self, project, docs=None, log_dir=None, command=None, time_limit=TIME_LIMIT):
        self.project = Path(project)
        self.docs = Path(docs or self.project / "docs")
        self.log_dir = Path(log_dir or self.project / "data" / "tro_ly")
        raw = os.environ.get("TRO_LY_LENH") if command is None else command
        self.command = DEFAULT_COMMAND if raw is None else raw.strip()
        self.time_limit = time_limit
        self.slots = threading.BoundedSemaphore(PARALLEL)

    def tokens(self):
        if self.command.lower() in OFF:
            return []
        if os.name != "nt":
            return shlex.split(self.command)
        # Windows: giữ nguyên dấu \ trong đường dẫn, chỉ bỏ một lớp ngoặc kép bọc ngoài mỗi phần
        return [token[1:-1] if len(token) > 1 and token[0] == token[-1] == '"' else token
                for token in shlex.split(self.command, posix=False)]

    def status(self):
        tokens = self.tokens()
        if not tokens:
            return {"bat": False, "ly_do": NOT_INSTALLED + " (TRO_LY_LENH đang tắt)"}
        program = tokens[0].format(python=sys.executable)
        if not (Path(program).is_file() or shutil.which(program)):
            return {"bat": False, "ly_do": NOT_INSTALLED}
        return {"bat": True, "models": list(MODELS), "gioi_han_giay": self.time_limit}

    def _system_file(self):
        self.log_dir.mkdir(parents=True, exist_ok=True)
        path = self.log_dir / "he_thong.txt"
        if not path.is_file() or path.read_text(encoding="utf-8") != SYSTEM_PROMPT:
            path.write_text(SYSTEM_PROMPT, encoding="utf-8")
        return path

    def _log(self, row):
        try:
            with (self.log_dir / "lich_su.jsonl").open("a", encoding="utf-8") as file:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def try_slot(self):
        return self.slots.acquire(blocking=False)

    def ask(self, request, stop):
        """Sinh các sự kiện {"t": "start"|"delta"|"done"|"error", ...}. Gọi khi đã giữ một chỗ (try_slot); tự trả chỗ khi xong.

        `stop` là threading.Event: đặt khi người dùng bấm dừng hoặc đóng kết nối.
        """
        started = time.monotonic()
        first = None
        answer = []
        process = None
        outcome = {"t": "error", "message": "Trợ lý không trả lời."}
        try:
            system = self._system_file()
            prompt = build_prompt(self.docs, request)
            model = MODELS[request.get("model", "haiku")]
            values = {"model": model, "system": str(system), "python": sys.executable}
            argv = [token.format(**values) for token in self.tokens()]
            flags = {"creationflags": 0x08000000} if os.name == "nt" else {"start_new_session": True}
            try:
                process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                           cwd=self.log_dir, **flags)
            except OSError:
                outcome = {"t": "error", "code": "chua_bat", "message": NOT_INSTALLED}
                yield outcome
                return
            yield {"t": "start", "model": model}
            lines = queue.Queue()
            errors = []

            def pump():
                for raw in process.stdout:
                    lines.put(raw)
                lines.put(None)

            threading.Thread(target=pump, daemon=True).start()
            threading.Thread(target=lambda: errors.append(process.stderr.read()), daemon=True).start()
            try:
                process.stdin.write(prompt.encode("utf-8"))
                process.stdin.close()
            except OSError:
                pass
            streamed, final, failed = False, "", ""
            while True:
                if stop.is_set():
                    outcome = {"t": "error", "code": "dung", "message": "Đã dừng."}
                    break
                left = self.time_limit - (time.monotonic() - started)
                if left <= 0:
                    outcome = {"t": "error", "code": "qua_gio", "message": f"Quá {self.time_limit} giây, đã dừng."}
                    break
                try:
                    raw = lines.get(timeout=min(0.25, left))
                except queue.Empty:
                    continue
                if raw is None:
                    process.wait(timeout=10)
                    break
                line = raw.decode("utf-8", "replace").strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                    kind, text = text_of(event) if isinstance(event, dict) else (None, "")
                except ValueError:
                    kind, text = "delta", line + "\n"  # lệnh in chữ thường (không stream-json)
                if kind == "delta" or (kind == "message" and not streamed) or (kind == "result" and not answer):
                    if kind == "delta":
                        streamed = True
                    if text:
                        first = first or time.monotonic()
                        answer.append(text)
                        yield {"t": "delta", "text": text}
                elif kind == "result":
                    final = text
                elif kind == "error":
                    failed = text
            if outcome.get("code") in {"dung", "qua_gio"}:
                pass
            elif failed:
                outcome = {"t": "error", "message": "Claude báo lỗi: " + _clip(failed, 200)}
            elif answer or final:
                outcome = {"t": "done"}
            else:
                stderr = (errors[0] if errors else b"").decode("utf-8", "replace")
                missing = re.search(r"not recognized|CommandNotFound|không được nhận|not found", stderr, re.I)
                outcome = {"t": "error", "code": "chua_bat" if missing else "loi",
                           "message": NOT_INSTALLED if missing else f"Trợ lý lỗi (mã {process.returncode})."}
            done = time.monotonic()
            outcome.update(first_ms=round((first - started) * 1000) if first else None, total_ms=round((done - started) * 1000))
            yield outcome
        finally:
            if process is not None:
                _kill(process)
                for pipe in (process.stdin, process.stdout, process.stderr):
                    try:
                        pipe.close()
                    except OSError:
                        pass
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    pass
            self.slots.release()
            self._log({"luc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "model": request.get("model"),
                       "man": request.get("screen"), "muc": (request.get("item") or {}).get("title"),
                       "cau_hoi": request.get("question"), "tra_loi": "".join(answer), "ket_qua": outcome.get("t"),
                       "ma": outcome.get("code"), "first_ms": outcome.get("first_ms"), "total_ms": outcome.get("total_ms")})
