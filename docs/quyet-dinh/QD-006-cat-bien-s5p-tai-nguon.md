# QD-006: Harmony cắt cả khung VN lẫn biến, chỉ lấy ~11 biến cần

Ngày: 2026-12-10 · Giai đoạn: 02 · Trạng thái: chốt

## Chọn gì
Mỗi yêu cầu Harmony (dịch vụ `podaac/l2-subsetter`) vừa cắt khung VN vừa chỉ lấy các biến trong `pipeline/thu_thap/chung.py: BIEN_CAN`:
toạ độ, thời gian, `carbonmonoxide_total_column` (+ bản khử sọc, độ chính xác), `qa_value`, gió ECMWF 10 m.
Gửi một job cho mỗi tháng; quỹ đạo nào job tháng bị kẹt thì lấy lẻ.

## So với gì (thí nghiệm `cat_s5p`, cùng 3 quỹ đạo ngày 10–11/03/2024)
| Phương án | MB/quỹ đạo | Giây/quỹ đạo | Điểm ảnh có giá trị |
|---|---|---|---|
| A. Cắt khung, giữ mọi biến (cách lúc khảo sát) | 1,43 | 33,7 | như nhau |
| B. Cắt khung + chỉ biến cần (chọn) | 0,30 | 22,3 | như nhau |
| C. Tải nguyên file toàn cầu | 226 | 8,1 | như nhau |

## Vì sao
B nhỏ hơn A ~4,8 lần và nhanh hơn, không mất điểm ảnh nào (đếm khớp 100% với A và C).
C nhanh nhất mỗi quỹ đạo vì mạng tốt, nhưng 2 năm phải kéo ~240 GB qua mạng và đĩa, gấp ~750 lần B.

## Lệch đề xuất không
Không. Slide 10 ghi "Harmony chỉ trả phần trong khung"; ở đây cắt thêm theo biến, cùng tinh thần.
Hệ quả: vùng `raw/` trên HDFS giữ file đã cắt biến chứ không phải file gốc đầy đủ; nếu cần biến khác (ví dụ averaging kernel) phải tải lại.

## Khi nào xem lại
Khi phân tích cần thêm biến ngoài danh sách (độ cao bề mặt, phân loại bề mặt, averaging kernel).
