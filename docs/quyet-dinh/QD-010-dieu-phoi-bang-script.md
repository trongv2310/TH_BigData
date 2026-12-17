# QD-010: Điều phối pipeline batch bằng script bash, không dùng Airflow

Ngày: 2026-12-17 (ghi lại quyết định đã làm ở GĐ06, 11/12) · Giai đoạn: 06 · Trạng thái: chốt

## Chọn gì
Một script `pipeline/chay_tat_ca.sh` chạy theo thứ tự: bật cụm → đưa dữ liệu thô lên HDFS → chuyển Parquet → nhân bản → `o_ngay` → phân tích GĐ05
→ xuất cho app → đếm số dòng 8 bảng và so với lần chạy chuẩn. Có cờ bỏ qua bước tải và cờ chọn giai đoạn; mỗi bước tự ghi thời gian vào `metrics/`.

## So với gì
| Phương án | Ưu | Nhược | Số đo |
|---|---|---|---|
| Script bash (chọn) | không thêm tiến trình chạy nền; chạy lại cả pipeline bằng một lệnh; tự kiểm số dòng | không có lịch chạy, giao diện theo dõi DAG | 28,2 phút cho cả pipeline, 8/8 bảng khớp |
| Airflow 3.3.2 (có sẵn trong WSL, slide 9 ghi "dự kiến") | có lịch, giao diện DAG, thử lại từng task | scheduler, webserver, cơ sở dữ liệu metadata thêm vài trăm MB RAM trong lúc WSL chỉ còn ~2,6 GB khi Spark chạy (GĐ01) | chưa đo |

## Vì sao
Dữ liệu lịch sử chỉ cần xử lý một lần; không có việc chạy theo lịch hằng ngày nào cần tới bộ lập lịch. RAM là chỗ hẹp nhất của cụm (QD-007).

## Lệch đề xuất không
Có: slide 9 vẽ "Airflow điều phối các bước batch (dự kiến)". Chấp nhận được vì đã ghi là dự kiến và QD môn không bắt buộc Airflow.

## Khi nào xem lại
Khi nối file NRT thật (QD-009) và cần chạy batch bổ sung hằng ngày: mỗi bước của `chay_tat_ca.sh` đã là một lệnh riêng, chuyển thành task Airflow được ngay.
