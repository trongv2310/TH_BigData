# QD-013: Trợ lý hỏi đáp trên dashboard gọi Claude Code CLI, Haiku mặc định

Ngày: 2026-12-18 · Giai đoạn: 07 (app) · Trạng thái: chốt

## Chọn gì
Nút **Hỏi** (góc dưới phải mọi màn) và nút **?** cạnh tiêu đề mỗi thẻ, mỗi ô KPI mở khung chat. Máy chủ app (`app/tro_ly.py`) gọi Claude Code CLI
ở chế độ không tương tác (`-p`, một lượt, `--tools=` tắt hết công cụ, `--safe-mode`, không lưu phiên), đưa câu hỏi qua stdin và truyền chữ về trình
duyệt dạng luồng (SSE). Model mặc định `claude-haiku-5-5`, chọn được `claude-sonnet-5-5`. Đây là công cụ học cho nhóm, không phải nội dung đồ án:
không đưa vào báo cáo, slide hay kịch bản.

## So với gì

| Phương án | Ưu | Nhược | Số đo (nếu có) |
|---|---|---|---|
| **Claude Code CLI qua hàm PowerShell `claude-ext`** | dùng tài khoản sẵn có của chủ máy, không cần khoá API trả tiền; app không cầm khoá | mỗi câu sinh một tiến trình (~1–2 s khởi động); cần CLI trên máy | Haiku: chữ đầu 4,8–8,4 s, tổng 7,6–11,6 s (`data/tro_ly/lich_su.jsonl`, 18/12) |
| Gọi API Anthropic bằng khoá | nhanh hơn, ít phụ thuộc | phải có khoá trả tiền, phải giữ khoá trong app | |
| Sonnet mặc định | trả lời kỹ, ít sai lý lẽ hơn | chậm hơn | chữ đầu 5,9–9,6 s, tổng 10,9–14,8 s |

## Vì sao
- Người hỏi cần câu trả lời ngắn khi đang xem màn; Haiku đủ cho giải thích thuật ngữ và đọc số trên thẻ, nhanh hơn Sonnet khoảng 3–4 s mỗi câu.
  Câu cần lý lẽ dài (vì sao chọn tầm dự báo, so sánh phương án) thì chọn Sonnet trong khung chat.
- Ngữ cảnh mỗi câu ≤ 12.000 ký tự (system prompt cố định ~5.000 ký tự tính riêng): số đang hiện trên màn (đầu trang, ô KPI), chữ và số của thẻ được hỏi,
  tối đa 3 lượt hỏi trước, và các đoạn nhật ký/QD của màn đó (bảng màn → tài liệu `SCREEN_DOCS` trong `app/tro_ly.py`) chọn theo chữ trùng với câu hỏi.
  System prompt dặn ưu tiên số trên màn hơn số trong nhật ký (nhật ký ghi ở các lần chạy cũ).
- Giới hạn 90 s mỗi câu, tối đa 2 câu chạy cùng lúc; bấm dừng hay đóng trang thì tắt cả cây tiến trình CLI.
- App không đọc, không log biến môi trường hay profile; log chỉ có câu hỏi, câu trả lời và thời gian, nằm trong `data/tro_ly/` (không lên git).

## Bật, tắt, đổi lệnh
- Biến môi trường `TRO_LY_LENH` (đặt trước khi chạy `app/chay.ps1`). Không đặt: trên Windows dùng
  `powershell.exe -NoLogo -NonInteractive -Command "claude-ext -p --model {model} ..."` (powershell phải nạp profile để có hàm `claude-ext`).
  Máy khác: `TRO_LY_LENH='claude -p --model {model} --output-format stream-json --verbose --include-partial-messages --no-session-persistence --tools= --safe-mode --strict-mcp-config --system-prompt-file {system}'`.
  Chỗ giữ: `{model}`, `{system}` (tệp system prompt), `{python}`.
- Tắt hẳn: `$env:TRO_LY_LENH='tat'`. Không có CLI hay tắt thì khung chat báo "Trợ lý chưa bật trên máy này", các màn khác chạy như cũ.
- Test: `python -m unittest app.tests.test_api` dùng lệnh giả `app/tests/claude_gia.py` (thành công, không có CLI, quá giờ, lỗi).

## Lệch đề xuất không
Có, phần thêm ngoài đề xuất: công cụ ôn tập cho nhóm, không thuộc nội dung bảo vệ. Không đổi bố cục các màn ngoài nút "?" nhỏ.

## Khi nào xem lại
Nếu Haiku hay trả lời sai số (dẫn số nhật ký cũ thay cho số trên màn) thì đổi mặc định sang Sonnet hoặc gửi thêm số của thẻ; nếu chữ đầu thường quá 15 s
thì cân nhắc giữ một tiến trình CLI chạy sẵn (`--input-format stream-json`).
