# Dữ liệu dashboard cần từ pipeline

Ưu tiên ghi theo `docs/du-lieu-app.md` của phía pipeline. Các tên dưới đây là gợi ý để thống nhất hợp đồng; dashboard có thể đọc tên và cột thực tế khi đã có mẫu.

| Ưu tiên | Bảng | Cột cần |
|---|---|---|
| Bản đồ ngày, tháng, chuỗi ô | `o_ngay`, tốt nhất phân vùng theo tháng | ngày địa phương, chỉ số ô hoặc tọa độ tâm, cột CO TB (mol/m²), số điểm ảnh |
| Lớp FIRMS | `firms`, tốt nhất phân vùng theo tháng | ngày địa phương, lat/lon điểm phát hiện, FRP nếu có. Cần bảng độc lập để giữ điểm không trùng ô có CO |
| So sánh TP.HCM và cả nước | `vung_ngay` hoặc `vung_thang` | ngày/tháng, nhãn vùng, CO trung bình, gió (ghi đơn vị), mưa (mm), ô có dữ liệu |
| CO & điểm cháy | Bảng tương quan GĐ05 | độ trễ ngày, phạm vi và định nghĩa điểm cháy lân cận, Pearson hoặc Spearman, cỡ mẫu; hình minh họa nếu có |
| ML | K-Means, dự báo, P95 | ô/cụm/đặc trưng cụm; mô hình/baseline/tập đánh giá/RMSE/MAE/R²; ô/ngày/CO/P95/tháng |
| Gần thời gian thực | Tệp trạng thái và tệp cảnh báo được thay nguyên tử | trạng thái chạy/tắt/phát lại, giờ cập nhật, độ trễ và định nghĩa, throughput, cảnh báo ô (CO/P95, thời điểm) |

Cần ghi định nghĩa nặng nhẹ của phép lấy trung bình (theo ô–ngày hay điểm ảnh), múi giờ, tên cột, phân vùng và trường hợp thiếu dữ liệu. Dashboard đọc tại Windows, nên chỉ cần bản xuất cục bộ; việc chạy cụm vẫn thuộc pipeline.

## Đã đối chiếu

Bản đồ và xu hướng đã đọc được `o_ngay`, `luoi_thang`, `diem_chay`, `co_ngay_vung`, `co_thang_vung`, `chay_ngay_vung` và `ranh_gioi_vn.geojson`. Xem [mô tả nguồn](du-lieu-app.md).

Các tên đã nối theo mã xuất GĐ05 gồm `tuong_quan`, `cum_o`, `cum_tom_tat`, `hoi_quy_ket_qua`, `hoi_quy_vung_ngay`, `bat_thuong_thang` và `nguong_p95`. App đọc các bảng trong `data/app/`; những bảng GĐ05 dạng CSV cũng có thể dùng từ `data/ket_qua/gd05/`. Màn GĐ06 đọc `data/app/stream/canh_bao.jsonl` và `so_do_stream.jsonl`.

