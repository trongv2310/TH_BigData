# QD-008: Lưu bảng trên HDFS bằng Parquet nén zstd, nhân bản 2

Ngày: 2026-12-10 · Giai đoạn: 03 · Trạng thái: chốt

## Chọn gì
Mọi bảng đã làm sạch (`s5p_co`, `firms`, `weather`, `o_ngay`, `output/`) ghi Parquet, nén zstd, hệ số nhân bản 2.
Vùng `raw/` và thư mục thí nghiệm giữ nhân bản 1 (tải lại được).

## So với gì (thí nghiệm `dinh_dang`, bảng CO năm 2024, 4.055.479 dòng, Spark trên YARN)
| Phương án | MB | Ghi (s) | q1 (s) | q2 (s) | q3 (s) |
|---|---|---|---|---|---|
| CSV | 480,1 | 9,6 | 2,9 | 5,4 | 3,0 |
| CSV gzip | 126,5 | 16,2 | 3,4 | 5,9 | 3,5 |
| Parquet snappy (mặc định Spark) | 110,7 | 4,0 | 0,15 | 0,6 | 0,3 |
| Parquet gzip | 90,6 | 4,9 | 0,15 | 0,6 | 0,3 |
| **Parquet zstd** | 92,1 | 3,3 | 0,11 | 0,6 | 0,2 |
| ORC snappy | 107,5 | 2,9 | 0,2 | 0,7 | 0,2 |
| ORC zstd | 90,8 | 3,5 | 0,2 | 0,6 | 0,3 |

Thời gian truy vấn là trung bình 3 lần sau 1 lần chạy nóng; số chi tiết trong `metrics/so_do.jsonl` (giai đoạn 03, `dinh_dang`).

## Vì sao
Parquet zstd nhỏ hơn CSV 5,2 lần, nhỏ ngang gzip nhưng ghi nhanh hơn, truy vấn nhanh hơn CSV 12–26 lần.
ORC zstd tương đương; chọn Parquet vì đúng slide 11 và pandas/pyarrow (dashboard sau này) đọc trực tiếp được.
Nhân bản 2 để minh hoạ chịu lỗi: thí nghiệm `nhan_ban` tắt 1 DataNode, bảng 1 bản sao không đọc được, bảng 2 bản sao vẫn đọc được;
3 bản tốn đĩa gấp 3 mà 4 DataNode chung một ổ nên không an toàn hơn thật.

## Lệch đề xuất không
Không (slide 11: Parquet). Kiểu nén và hệ số nhân bản slide không nói.

## Khi nào xem lại
Nếu đĩa F: xuống gần 5 GB: hạ bảng sạch về nhân bản 1.
