# QD-app-01 · Starlette, PyArrow và giao diện web chạy ngoại tuyến

Giai đoạn 07 · 11/12/2026

## Chọn gì

Starlette và Uvicorn phục vụ API và giao diện tĩnh trên một cổng. PyArrow đọc Parquet theo ngày hoặc tháng và chỉ lấy các cột cần thiết. JavaScript, CSS, Canvas và SVG dựng giao diện, bản đồ và biểu đồ. Dùng Playwright có sẵn để kiểm tra trên Chromium.

## So với gì

| Phương án | Điểm thuận | Chi phí |
|---|---|---|
| Streamlit | Tạo màn xem bảng và đồ thị nhanh, đã có trên máy | Khó bố trí thanh điều hướng, bản đồ chọn ô và giao diện điện thoại theo yêu cầu |
| React/Vite và thư viện bản đồ | Hệ sinh thái thành phần lớn, tiện khi dashboard mở rộng | Cần xác nhận trước khi tải các thư viện mới, có thêm bộ build |
| Starlette và giao diện web tĩnh | Một lệnh chạy, tận dụng thư viện đã có, chủ động bố trí và chủ đề | Tự triển khai tương tác bản đồ, đồ thị và vòng đời màn hình |

## Căn cứ

Lưới 0,1° đã tổng hợp, nên chỉ cần tải khung thời gian đang mở và truy vấn riêng chuỗi của một ô. Màn Nhật ký dùng biểu đồ và hình đã xuất tại máy. Cách triển khai này độc lập với cụm WSL và các dịch vụ bản đồ trực tuyến.

FastAPI 0.115.6 trên máy không khởi tạo được với Starlette 1.2.1. App dùng trực tiếp Starlette để chạy bằng bộ thư viện hiện có.

## Đối chiếu đề xuất

Giữ dashboard web, KPI, bản đồ, biểu đồ và danh sách cảnh báo như slide đề xuất. Kế hoạch GĐ07 cân nhắc Streamlit và để chốt stack khi bắt đầu triển khai.

## Khi nào xem lại

Xem lại khi cần nhiều lớp bản đồ ngoài phạm vi hiện tại hoặc các thành phần tương tác đủ phức tạp để dùng chung giữa nhiều ứng dụng.

