# Theo dõi cột CO trên Việt Nam từ vệ tinh

Đồ án môn Thực hành Big Data của nhóm 4 tích hợp số đo cột CO từ Sentinel‑5P TROPOMI với điểm cháy NASA FIRMS và thời tiết Open‑Meteo. Cột CO có đơn vị mol/m² và biểu thị lượng CO trong cả cột khí quyển.

- **Batch** — HDFS, Parquet và Spark trên YARN dùng để lưu trữ dữ liệu, tổng hợp theo ô và ngày, rồi phân tích cùng các nguồn điểm cháy và thời tiết.
- **Gần thực** — Kafka và Spark Structured Streaming phát lại dữ liệu vệ tinh để minh hoạ luồng xử lý và cảnh báo khi cột CO vượt ngưỡng.

## Cấu trúc

| Thư mục | Nội dung |
| --- | --- |
| `pipeline/` | Thu thập dữ liệu, hạ tầng, các job Spark và demo streaming |
| `app/` | Dashboard bản đồ, xu hướng cột CO, điểm cháy và cảnh báo |
| `docs/` | Hướng dẫn demo, nhật ký, quyết định kỹ thuật và báo cáo của nhóm |
| `metrics/` | Số đo của các thí nghiệm và lần chạy |
| `SlideDeXuat/` | Slide đề xuất của nhóm |

## Chạy demo

Làm theo [hướng dẫn chạy demo](docs/HUONG_DAN_DEMO.md) để chuẩn bị dữ liệu, bật cụm trong WSL, chạy pipeline và mở dashboard. Khi dữ liệu đầu vào đã sẵn sàng, chạy lệnh sau từ thư mục gốc trên Windows rồi mở [dashboard](http://127.0.0.1:8765).

```powershell
powershell -ExecutionPolicy Bypass -File .\app\chay.ps1
```

![Màn tổng quan của dashboard cột CO trên Việt Nam](docs/screenshots/app-tong-quan-light-desktop-qa.png)

## Công cụ hỗ trợ

Trong quá trình làm đồ án, nhóm có dùng Claude (Anthropic) để hỗ trợ viết code và tài liệu.
