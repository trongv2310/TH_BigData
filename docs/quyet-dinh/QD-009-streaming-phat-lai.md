# QD-009: Nhánh streaming chạy chế độ phát lại, chưa nối file NRT thật

Ngày: 2026-12-17 (ghi lại quyết định đã làm ở GĐ06, 11/12) · Giai đoạn: 06 · Trạng thái: chốt cho buổi bảo vệ

## Chọn gì
Producer `pipeline/stream/producer_phat_lai.py` đọc file Sentinel-5P OFFL đã tải (mặc định tháng 03/2025), gửi từng điểm ảnh vào Kafka như thể file vừa về.
Phần sau Kafka (Spark Structured Streaming, so ngưỡng P95, ghi cảnh báo) giống hệt khi chạy với file NRT thật.

## So với gì
| Phương án | Ưu | Nhược | Số đo |
|---|---|---|---|
| Phát lại file OFFL (chọn) | đo được thông lượng, độ trễ, kiểm chéo với batch; demo lúc nào cũng có dữ liệu | dữ liệu không phải của hôm nay | 389.396 bản ghi không mất; trễ TB 4,9–5,3 s (trigger 5 s); khớp batch 100% / 99,65% |
| Nối file NRT thật (slide 9, 13) | đúng chữ "gần thực" của đề tài | chỉ 2–3 file/ngày qua VN, đều quanh 13:30 giờ VN; ngoài khung giờ đó demo không có gì mới; không đủ dữ liệu để đo | NRT 16/12: chụp 13:23–13:28, có trên máy chủ 14:10–14:30 (trễ 45–65 phút) |
| FIRMS NRT qua API (slide 15) | điểm cháy cập nhật nhiều lần trong ngày | cần MAP_KEY; chưa viết producer riêng | file 24 giờ công khai cập nhật 16:43 ngày 16/12 |

## Vì sao
Mục tiêu của nhánh streaming trong đồ án là chứng minh đường ống Kafka → Structured Streaming → cảnh báo chạy đúng và đủ nhanh.
Việc đó cần luồng dữ liệu đều, lặp lại được và có đáp án để so (batch). File NRT thật quá thưa để làm việc này trong thời gian đồ án.

## Lệch đề xuất không
Có: slide 9 và 13 vẽ producer "hỏi định kỳ file NRT và FIRMS NRT mới". Chấp nhận được vì slide ghi nhánh streaming là "dự kiến",
và khi trình bày phải nói rõ là phát lại. Độ trễ thật khi nối NRT = trễ của NASA (~0,9 giờ) + trễ hệ thống (~5 s).

## Khi nào xem lại
Nếu cần demo dữ liệu trong ngày: thêm producer hỏi NASA CMR mỗi 10 phút, tải file NRT mới bằng token có sẵn, gửi vào cùng topic `co_vetinh_s5p`
(chỉ đổi chỗ lấy file, consumer giữ nguyên). Muốn thấy dữ liệu của chính ngày demo thì buổi demo phải sau khoảng 14:30.
