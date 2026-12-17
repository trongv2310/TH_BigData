# Dashboard Cột CO Việt Nam

Dashboard GĐ07 chạy trên Windows. Mở `http://127.0.0.1:8765` sau khi chạy lệnh dưới đây từ thư mục đồ án.

```powershell
powershell -ExecutionPolicy Bypass -File .\app\chay.ps1
```

| Màn hình | Nguồn |
|---|---|
| Tổng quan | Số đo GĐ02–04, trạng thái trong `docs/STATUS.md`, lát cắt bản đồ gần nhất |
| Bản đồ CO | Lưới ô 0,1°, chuỗi ô–ngày và NASA FIRMS từ `data/app/` |
| TP.HCM & xu hướng | Bảng tổng hợp CO theo vùng từ GĐ04, gió và mưa Open-Meteo |
| CO & điểm cháy | Điểm cháy FIRMS, bảng tương quan theo độ trễ và hình GĐ05 |
| Phân tích & ML | Phân cụm, chỉ số hồi quy, ngưỡng và ô–ngày vượt P95 từ GĐ05 |
| Gần thời gian thực | Trạng thái, số đo và cảnh báo xuất từ GĐ06 |
| Hệ thống Big Data | Toàn bộ `metrics/so_do.jsonl` và phần đối chiếu trong nhật ký |
| Nhật ký | `docs/nhat-ky/`, `docs/quyet-dinh/`, `docs/hinh/` |

Starlette, Uvicorn và PyArrow đọc dữ liệu cục bộ, giao diện web JavaScript chia theo màn hình. Bản đồ lưới dùng Canvas, chạy ngoại tuyến. Xem [quyết định chọn stack](quyet-dinh/QD-app-01-stack.md) và [hướng dẫn cấu hình](../app/README.md).

## (a) Trước khi làm

Ưu tiên dựng Tổng quan, Hệ thống và Nhật ký trên số đo đã có, rồi nối lần lượt các bảng GĐ04–06. So sánh frontend độc lập với Streamlit và React/Vite trong quyết định chọn stack.

Mục tiêu kiểm tra trên máy demo: một lệnh khởi động, mở Tổng quan dưới 2 giây sau khi API sẵn sàng (ước lượng vì chỉ đọc JSONL và một lát cắt Parquet), xem được từng dòng số đo, hiển thị đủ 8 màn ở chiều rộng 390 px và kiểm tra hai giao diện sáng/tối bằng Playwright.

![Khung Tổng quan](screenshots/app-mockup-tong-quan.png)

## (b) Đã làm gì

- Nối sáu màn Tổng quan, Bản đồ CO, TP.HCM & xu hướng, CO & điểm cháy, Hệ thống Big Data và Nhật ký với dữ liệu dự án. Bản đồ đọc `o_ngay`, `luoi_thang` và `diem_chay`, có Hoàng Sa và Trường Sa.
- Ghép chuỗi vùng theo ngày từ `co_ngay_vung` và `chay_ngay_vung` để tính Pearson với độ trễ 0–2 ngày. Bảng ô–ngày Spark của GĐ05 sẽ hiển thị riêng khi có dữ liệu.
- Tích hợp đọc đầu ra K-Means, hồi quy, ngưỡng P95 và tệp streaming theo hợp đồng của pipeline. Màn Gần thời gian thực giữ cảnh báo cũ và tự đọc tệp xuất mỗi 10 giây.

## (c) Kiểm tra

| Kiểm tra | Kết quả |
|---|---|
| Một lệnh chạy trên Windows | Mở được tại `http://127.0.0.1:8765` bằng `app/chay.ps1` |
| Cú pháp và API | Qua kiểm tra Python, JavaScript và 8 test API |
| Tổng quan tới lúc bản đồ hiện | Trung vị 0,38 giây qua 2 lượt Chromium desktop, khi máy chủ đã sẵn sàng |
| Tương tác | Chọn kỳ, bật FIRMS, mở chuỗi ô, đổi vùng và độ trễ, lọc/phân trang số đo, mở nhật ký và ảnh đều qua Playwright |
| Hai chủ đề và hai kích thước | 32 ảnh từ 8 màn ở 1440 × 1000 và 390 × 844 |

## (d) Ảnh giao diện

[Thư mục ảnh sáng/tối và desktop/điện thoại](screenshots/)

![Tổng quan trên desktop, giao diện tối](screenshots/app-tong-quan-dark-desktop.png)

## (e) So với kỳ vọng

Đạt các mục khởi động, thời gian mở Tổng quan và hiển thị trên hai kích thước. Bảng Hệ thống phân trang từ tệp số đo gốc, giữ phương án, nhãn, lần chạy, đơn vị và ghi chú. Các phép đo đang chạy sẽ xuất hiện khi pipeline ghi thêm vào JSONL.

## (f) Đầu ra cần kiểm tra tiếp

Tại thời điểm chụp ảnh, nguồn GĐ05 và GĐ06 chưa có bảng kết quả cục bộ. Màn ML hiển thị trạng thái chờ dữ liệu, màn Gần thời gian thực hiển thị “Demo streaming đang tắt”. Kiểm thử API kiểm tra được hợp đồng P95 và cảnh báo bằng mẫu nhỏ riêng. Chụp lại hai màn sau khi pipeline có bản xuất thật để bổ sung minh chứng.

## Duyệt giao diện lượt 1

Màn Hệ thống mở ở bảng tổng hợp. Mỗi nhóm giữ riêng giai đoạn, thí nghiệm, chỉ số, phương án, nhãn và đơn vị để so đúng phạm vi. Cột trung bình, min–max và lượt đo lấy từ các dòng trong nhóm. Mở “Xem từng lần đo” để xem bảng gốc.

Khối Dòng chảy dữ liệu ưu tiên `metrics/so_do.jsonl`. Dung lượng bản xuất ô–ngày và số dòng, dung lượng bảng CO theo tháng × vùng lấy từ `data/app/danh_muc.json` khi chưa có phép đo tương ứng trong JSONL. Đưa chuột lên giá trị để xem nguồn.

## Kiểm tra sau GĐ05 và GĐ06

- [Phân tích & ML](screenshots/app-phan-tich-dark-desktop.png) đọc các bảng xuất thật. Bộ lọc vùng và mùa cho thấy Pearson r ở ba độ trễ, kèm số ô–ngày. Mùa khô có cột CO trung bình cả nước gấp 1,49 lần mùa mưa. Bản đồ hiển thị hai cụm, chọn theo điểm silhouette cao nhất trong k = 2–8. GBT giảm RMSE 1,3% so với mốc khí hậu ô–tháng, thấp hơn mục tiêu 10%. Màn P95 đối chiếu theo ngày trên cùng phạm vi đất liền với báo cáo GĐ05.
- [Gần thời gian thực](screenshots/app-streaming-dark-desktop.png) đọc hai tệp JSONL của demo và giữ cảnh báo lịch sử khi demo tắt. Độ trễ và thông lượng trong lô lấy từ sink. Số đo đối chứng theo chu kỳ và tốc độ gửi của producer lấy từ `metrics/so_do.jsonl`.
- Tổng quan đọc bảng tiến độ trong `STATUS.md` và hiện số đo chính của GĐ05/GĐ06. Màn Hệ thống có mục đối chiếu phân vùng/AQE, số executor và chu kỳ Kafka–Spark.
- Đã chạy 11 test API và kiểm tra Playwright trên tám màn, hai chủ đề, hai kích thước. Giao diện P95 đã kiểm với một ngày có ô vượt và hiển thị bảng giá trị đối chiếu.

## Demo Kafka và kiểm chéo

- Cảnh báo trên dashboard lấy từ sink hiện hành và chỉ hiện ô có cờ `trong_vn`. Tên tỉnh, vùng và tỷ lệ đất liền lấy từ trường mới của pipeline.
- Kiểm chéo theo ngày trong tháng 03/2025 ghi nhận 1.709 cảnh báo chung. Khớp 100% theo batch (1.709/1.709) và 99,65% theo stream (1.709/1.715). Một quỹ đạo có thể bị chia qua hai lô xử lý, làm phát sinh cảnh báo ở một phần của ô.
- Màn Hệ thống hiện tổng thời gian chạy lại là 28,2 phút, liên kết tới 13 bước trong `metrics/so_do.jsonl` và [biểu đồ đã xuất](hinh/06-chay-lai-toan-bo.png).
- Lượt chụp cuối ngày 11/12/2026 bắt đầu kiểm demo lúc 05:19:45 (giờ Việt Nam). Playwright thấy dashboard tự cập nhật lô 4 và cảnh báo lúc 05:20:24. Tệp cảnh báo tăng từ 60 lên 67 dòng trong lượt này, tức thêm 7 cảnh báo. Lô 4 có độ trễ trung bình 9,05 giây, P95 13,55 giây và thông lượng xử lý khoảng 2.782 bản ghi/giây (9.987 bản ghi trong 3,59 giây).
- Lệnh bật demo được giữ phiên Bash thêm 5 giây để producer kịp tách phiên. Đã chạy lệnh tắt demo và tắt cụm sau khi chụp. Lúc 05:20:49, `jps` chỉ còn tiến trình kiểm tra.
- Ảnh khi Kafka đang phát lại: [tối desktop](screenshots/app-streaming-dark-desktop.png), [sáng desktop](screenshots/app-streaming-light-desktop.png), [tối điện thoại](screenshots/app-streaming-dark-mobile.png), [sáng điện thoại](screenshots/app-streaming-light-mobile.png).

## Sau nghiệm thu QA

- Streaming mặc định chỉ hiện mức vượt từ 1%. Khi bỏ lọc, cảnh báo có mức vượt quá nhỏ để thể hiện trong sink được ghi `< 0,1%`. Giờ quét vệ tinh và giờ ghi cảnh báo đều hiển thị theo giờ Việt Nam. Đường độ trễ tách khi lô cách nhau trên 30 giây hoặc số lô bắt đầu lại. Ghi chú chỉ rõ thí nghiệm dùng trigger 5 s và cấu hình demo dùng trigger 10 s với producer gửi 1.000 bản ghi/s.
- Hệ số r cùng ngày của chuỗi quốc gia (0,691) còn ảnh hưởng mùa vụ. Kết quả chính của GĐ05 lấy từ ô–ngày sau khi trừ nền tháng của CO (r = 0,071). Bảng hồi quy giữ 5 chữ số thập phân cho RMSE/MAE và 3 cho R².
- Giao diện lần đầu theo thiết lập sáng/tối của hệ điều hành và lưu lựa chọn khi người xem bấm nút đổi. Ảnh trong Nhật ký mở phóng to khi bấm, đóng bằng nút hoặc phím Esc.
- Ảnh QA dùng hậu tố `-qa.png` và dùng các cảnh báo đã ghi trong sink. [Streaming desktop](screenshots/app-streaming-dark-desktop-qa.png) · [Streaming điện thoại, bỏ lọc](screenshots/app-streaming-light-mobile-qa.png) · [Phóng ảnh Nhật ký](screenshots/app-nhat-ky-dark-desktop-qa.png)

