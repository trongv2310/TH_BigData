# QD-011: Nối dữ liệu thật (Sentinel-5P NRTI, FIRMS 24 giờ) vào nhánh streaming

Ngày: 2026-12-18 · Giai đoạn: 09 · Trạng thái: chốt · Thay một phần QD-009 (phát lại không còn là chế độ duy nhất, giữ làm dự phòng)

## Chọn gì
Thêm producer `pipeline/stream/producer_nrt.py`: cứ 10 phút hỏi NASA CMR tìm granule Sentinel-5P L2 CO bản NRTI giao khung VN, tải nguyên file
bằng token Earthdata, gửi từng điểm ảnh vào cùng topic `co_vetinh_s5p` (schema cũ thêm trường `nguon`, `gr`, `t_cmr`, `t_ph`, `bu`).
Lúc bật, producer nạp bù các lượt bay của 3 ngày gần nhất mà NASA còn giữ, nên lúc nào bật cũng có dữ liệu thật để xem.
Cùng tiến trình tải 4 file FIRMS 24 giờ công khai (không cần khoá) mỗi 30 phút. Consumer giữ nguyên logic cảnh báo,
thêm phần gom mọi ô quỹ đạo × ô (tổng CO, số điểm, ngưỡng) để dashboard vẽ bản đồ lượt bay, và tách độ trễ NASA với độ trễ hệ thống.
Bật bằng `bash pipeline/infra/demo_stream.sh bat_that`; `bat` (phát lại 03/2025) giữ nguyên làm phương án dự phòng.

## So với gì
| Việc | Phương án | Ưu | Nhược | Số đo |
|---|---|---|---|---|
| Lấy file NRTI | **Tải nguyên file, cắt khung khi đọc (chọn)** | chạy được ngay; cùng hàm đọc `doc_mot_file` của GĐ03 | tải 15–37 MB/granule thay vì vài MB | 4 granule có điểm trong khung: 93,3 MB, 94,6 s tải |
| | Harmony cắt khung + biến (như GĐ02) | file nhỏ | Harmony không hỗ trợ collection NRTI: `capabilities` trả `subsetting` = false; thêm vài phút chờ job | không chạy được |
| Nguồn dữ liệu demo | **Dữ liệu thật + nạp bù 3 ngày (chọn)** | đúng chữ "gần thực"; lúc nào bật cũng có 2–4 lượt bay thật | lượt bay mới chỉ có khoảng 13:30–14:30 mỗi ngày | 2 lượt bay 16–17/12 (40.675 điểm ảnh, 1.424 cảnh báo) |
| | Chỉ phát lại (QD-009) | luồng dày, đo được thông lượng | không phải dữ liệu hôm nay | giữ làm dự phòng |
| Chu kỳ hỏi CMR | **10 phút (chọn)** / 2 phút | 10 phút: 144 lần hỏi/ngày, đủ nhẹ | chờ phát hiện trung bình ~5 phút (ước lượng: nửa chu kỳ) | so với trễ NASA 43–51 phút, phần chờ này nhỏ |
| Điểm cháy | **File 24 giờ công khai (chọn)** / API FIRMS có MAP_KEY | không cần khoá | cập nhật theo nhịp NASA (~vài giờ) | 2.312 điểm trong khung lúc 01:03 18/12 |
| Gom ô cho bản đồ | **Ngay trong consumer (chọn)** / job Spark định kỳ | không thêm job (máy 16 GB, một consumer); cập nhật ngay khi có lượt bay | consumer ghi thêm một file | một lượt bay 7.670–8.692 ô |

Đối chứng nguồn: cùng quỹ đạo 47483 (12/12), cột CO NRTI và OFFL khớp r = 0,999, lệch trung vị −0,09%; ô đất liền VN vượt P95: NRTI 277, OFFL 265
(`metrics`, thí nghiệm `nrti_vs_offl`). Ngưỡng P95 tính từ OFFL dùng được cho NRTI.

## Vì sao
Mục tiêu môn là xử lý dữ liệu thời gian thật; dashboard phải xem được dữ liệu của hôm nay. Phần sau Kafka đã chứng minh được ở GĐ06,
nên chỉ cần đổi chỗ lấy file như QD-009 đã dự tính. Nạp bù giải quyết đúng nhược điểm chính của QD-009 (ngoài 13:30–14:30 không có gì để xem).
Gom ô trong consumer vì không được chạy song song hai ứng dụng Spark trên máy demo.

## Lệch đề xuất không
Không: đây là phần slide 9 và 13 vẽ ("producer hỏi định kỳ file NRT và FIRMS NRT mới"). FIRMS lấy file 24 giờ công khai thay vì API vì không có khoá;
điểm cháy không đi qua Kafka mà ghi thẳng file cho dashboard (vài nghìn điểm, đổi mỗi vài giờ, không cần xử lý luồng).

## Khi nào xem lại
- Nếu NASA bật Harmony cho NRTI: chuyển sang cắt khung ở nguồn như QD-006 (giảm dung lượng tải).
- Nếu cần cảnh báo nhanh hơn: giảm chu kỳ hỏi còn 2–3 phút; phần trễ lớn nhất vẫn là NASA (43–51 phút, không đổi được).
  Lượt nhận trực tiếp đầu tiên (18/12, quỹ đạo 47568) cho thấy phía NASA còn có thể chậm hơn nhiều: CMR chưa trả về granule tới sau 14:44 (dấu thời gian 13:36),
  GES DISC báo HTTP 502 ba vòng hỏi; trễ hệ thống đo được 132 phút, trong đó phần của hệ thống sau khi tải được chỉ 51 giây (nhật ký 09).
- Nếu số ô vượt P95 tiếp tục cao (12/12/2026: ~14% ô đất liền ở cả NRTI lẫn OFFL; 16–17/12: ~30%; theo định nghĩa P95 chỉ ~5%): ngưỡng 2024–2025 có thể thấp so với năm 2026; cân nhắc ngưỡng cập nhật theo năm.
