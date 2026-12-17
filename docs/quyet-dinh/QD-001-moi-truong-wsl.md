# QD-001: Chạy Hadoop, Spark, Kafka trong WSL Ubuntu đã có sẵn

Ngày: 2026-12-10 · Giai đoạn: 01 · Trạng thái: chốt

## Chọn gì
Dùng WSL Ubuntu 22.04 trên máy (đĩa ảo nằm ở `F:\HK1_Nam04\BigData\WSL_Ubuntu`), trong đó đã có Hadoop 3.3.6 với script bật 4 DataNode,
PySpark 3.5.1, gói Spark–Kafka 3.5.1, Kafka 4.1.2 chế độ KRaft, Airflow 3.3.2, Java 8 và 17. Chỉ cài thêm thư viện Python `h5py`, `pyarrow`, `pandas`.

## So với gì
| Phương án | Ưu | Nhược |
|---|---|---|
| WSL có sẵn | không tải gì lớn; đã chạy ổn ở đồ án môn trước; giống bài thực hành tuần 2 (Ubuntu, pseudo-distributed) | máy khác trong nhóm phải cài tay; phải bật đúng thứ tự |
| Docker Compose | nhóm dựng lại dễ bằng một file | phải tải image Hadoop/Kafka (vài GB, ước lượng); thêm một lớp máy ảo tốn RAM; khác bài thực hành |
| Hadoop bản Windows (`F:\HK1_Nam04\BigData\hadoop-3.3.6`) | nhẹ nhất | Spark, Kafka trên Windows hay lỗi đường dẫn và quyền; Airflow không chạy trên Windows |

## Vì sao
Theo quy ước của chủ: dùng cái máy đã có, không tải lại. Môi trường WSL đã có đủ thành phần mà đề xuất cần (HDFS, YARN, Spark, Kafka, Airflow).
Số kiểm tra ngày 10/12/2026 ghi trong `docs/nhat-ky/00-khao-sat-va-ke-hoach.md`.

## Lệch đề xuất không
Không. Slide 9 và 11 ghi "HDFS + YARN như bài thực hành".

## Khi nào xem lại
Nếu thành viên khác phải chạy được toàn bộ hệ thống trên máy họ thì viết thêm Docker Compose (không thay WSL trên máy demo).
Nếu RAM không đủ chạy HDFS + YARN + Kafka + Spark streaming cùng lúc (đo ở GĐ01) thì giảm số DataNode hoặc tách lịch chạy.
