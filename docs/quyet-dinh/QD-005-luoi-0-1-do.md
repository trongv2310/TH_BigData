# QD-005: Gộp CO và điểm cháy về lưới ô 0,1°

Ngày: 2026-12-10 · Giai đoạn: 04 · Trạng thái: chốt tạm, xác nhận bằng Spark trên toàn bộ 2 năm ở GĐ04

## Chọn gì
Lưới ô vuông 0,1° (~11 km) bắt đầu từ góc lon 102,1, lat 8,2. CO và điểm cháy gộp theo ô–ngày; thời tiết lấy điểm gần nhất.

## So với gì (đo thử trên 14 ngày mẫu 2025, điểm qa > 0,5)
| Lưới | Ô có dữ liệu/ngày | Điểm ảnh/ô | Ô chỉ có 1 điểm | Ô–ngày 2 năm |
|---|---|---|---|---|
| 0,05° | 10.326 | 1,0 | 99% | ~7,5 triệu |
| 0,1° (chọn) | 5.129 | 2,0 | 27% | ~3,7 triệu |
| 0,25° | 1.219 | 8,0 | 9% | ~0,9 triệu |

Số đo: `metrics/so_do.jsonl`, giai đoạn 00, thí nghiệm `uoc_luong_luoi`; hình `docs/hinh/00-uoc-luong-diem-anh-moi-o.png`.

## Vì sao
Điểm ảnh TROPOMI cỡ 5,5 × 7 km nên ô 0,05° gần như chỉ chứa 1 điểm, không giảm được nhiễu. Ô 0,25° rộng ~28 km làm nhoè đám cháy
(điểm cháy FIRMS chính xác tới 375 m). 0,1° giữ chi tiết mà mỗi ô vẫn có trung bình 2 điểm ảnh.

## Lệch đề xuất không
Không. Slide 15: "gộp về chung lưới ô và khung giờ rồi mới ghép".

## Khi nào xem lại
Nếu trên 2 năm tỉ lệ ô chỉ có 1 điểm vượt 40%, hoặc phân tích cần mức tỉnh/vùng hơn là mức ô.
