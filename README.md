# Cột CO Việt Nam

Dashboard đồ án Thực hành Big Data. Dữ liệu lịch sử từ Sentinel-5P TROPOMI, NASA FIRMS và Open-Meteo.

## Chạy trên Windows

Từ thư mục gốc của đồ án, chạy:

~~~powershell
powershell -ExecutionPolicy Bypass -File .\app\chay.ps1
~~~

Mở [dashboard](http://127.0.0.1:8765). Dùng Ctrl+C để tắt máy chủ. App dùng Python, Starlette, Uvicorn và PyArrow. Các thư viện runtime đã có trên máy demo và được liệt kê trong [requirements.txt](requirements.txt). Giao diện dùng JavaScript và CSS tĩnh, nên lệnh chạy phục vụ trực tiếp các tệp đã kiểm tra.

## Cấu hình

| Tham số PowerShell | Biến môi trường | Mặc định từ thư mục đồ án |
|---|---|---|
| -Port | | 8765 |
| -Data | CO_APP_DATA | data/app |
| -Metrics | CO_APP_METRICS | metrics/so_do.jsonl |
| -Docs | CO_APP_DOCS | docs |

Đường dẫn tương đối tính theo thư mục đang đứng khi chạy lệnh. Cổng chỉ lắng nghe trên máy cục bộ. Dashboard đọc tệp nguồn đã xuất và tự nhận các tệp mới khi tải lại trang. Riêng màn Gần thời gian thực kiểm tra tệp xuất mỗi 10 giây.

Màn CO & điểm cháy tính Pearson trên hai chuỗi ngày theo vùng từ GĐ04. Khi có kết quả GĐ05, bảng Spark xuất hiện bên dưới với phương pháp ô–ngày riêng. Màn ML nhận các file .parquet hoặc .csv theo tên của pipeline, ưu tiên data/app rồi đọc data/ket_qua/gd05 nếu có. P95 theo ngày cần bảng nguong_p95 và bảng o_ngay.

Màn Gần thời gian thực đọc `data/app/stream/canh_bao.jsonl` và `so_do_stream.jsonl`. App hiện tỉnh hoặc vùng cho cảnh báo có `trong_vn: true`. Cảnh báo của sink hiện hành vẫn xem được khi demo tắt. Các tệp trong `stream/cu/` là dữ liệu đối chiếu của pipeline.

Dòng trạng thái ưu tiên `stream/trang_thai.json` nếu pipeline xuất. Nếu chỉ có số đo, một lô demo ghi trong vòng 45 giây được đánh dấu là vừa nhận dữ liệu phát lại. Thông lượng xử lý tính bằng số bản ghi chia thời gian xử lý lô. Độ trễ và tốc độ gửi của thí nghiệm Kafka được trình bày riêng.

Khối Kiểm chéo với batch cộng số cảnh báo chung và tổng mỗi bên từ `stream/kiem_cheo_ngay.json` rồi tính tỷ lệ theo từng bên.

## Kiểm tra

Từ thư mục gốc đồ án, kiểm tra cú pháp Python/JavaScript và chạy test API:

~~~powershell
powershell -ExecutionPolicy Bypass -File .\app\kiem-tra.ps1
~~~

Khi máy chủ đang chạy, kiểm tra tương tác và chụp cả tám màn ở hai chủ đề và hai kích thước:

~~~powershell
python app/tests/chup_man_hinh.py
~~~

Khi pipeline đang chạy demo phát lại, kiểm tra tự làm mới và chụp riêng màn streaming bằng `python app/tests/chup_man_hinh.py --pages streaming --live-stream`.

Kiểm thử dùng Node, httpx và Playwright đã cài trên máy demo. Script ưu tiên Chromium đã có trong bộ nhớ đệm của Playwright và dùng Microsoft Edge nếu không thấy Chromium. Ảnh ở docs/screenshots.

Xem [tài liệu màn hình và nguồn dữ liệu](../docs/app.md).

## Công cụ hỗ trợ

Trong quá trình làm đồ án, nhóm có dùng Claude (Anthropic) để hỗ trợ viết code và tài liệu.
