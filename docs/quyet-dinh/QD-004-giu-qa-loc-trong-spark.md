# QD-004: Giữ cột qa trong bảng s5p_co, lọc qa > 0,5 bằng Spark

Ngày: 2026-12-10 · Giai đoạn: 03 · Trạng thái: chốt

## Chọn gì
Khi chuyển NetCDF sang Parquet chỉ bỏ điểm ngoài khung VN và điểm không có giá trị CO (giá trị fill). Giữ lại mọi điểm còn lại kèm cột `qa`.
Bước lọc qa > 0,5 làm trong Spark ở GĐ04.

## So với gì
| Phương án | Số dòng 2 năm (ước lượng) | Ưu | Nhược |
|---|---|---|---|
| Lọc qa lúc tiền xử lý (slide 10) | ~7,6 triệu | bảng nhỏ hơn ~16% | không đo lại được tỉ lệ dùng được; đổi ngưỡng phải tải và chuyển lại từ đầu |
| Giữ qa, lọc trong Spark (chọn) | ~9,1 triệu | thử được ngưỡng 0,5 và 0,7; tính tỉ lệ dùng được theo ngày/tháng bằng Spark; bước làm sạch chạy phân tán | tốn thêm ~0,04 GB Parquet |

## Vì sao
Chênh lệch dung lượng nhỏ (~1,5 triệu dòng × 30,4 B ≈ 0,04 GB), đổi lại giữ được thông tin độ tin cậy (Veracity) mà slide 4 dùng làm một trong 4 chữ V,
và phần làm sạch dữ liệu chuyển sang Spark, đúng tiêu chí "xử lý phân tán".

## Lệch đề xuất không
Có, lệch nhẹ slide 10 (thứ tự bước lọc). Kết quả cuối không đổi: mọi phân tích vẫn chỉ dùng điểm qa > 0,5.

## Khi nào xem lại
Nếu đĩa F: không đủ chỗ (rất khó vì chênh lệch chỉ ~0,04 GB).
