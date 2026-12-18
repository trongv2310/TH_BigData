# QD-012: Dự báo cột CO 1–3 ngày bằng HistGradientBoosting trên bản xuất batch, chạy thật sau mỗi lượt bay

Ngày: 2026-12-18 · Giai đoạn: 10 · Trạng thái: chốt

## Chọn gì
Mỗi tầm h = 1, 2, 3 ngày một mô hình `HistGradientBoostingRegressor` (scikit-learn) học độ lệch của cột CO ô–ngày D+h so với khí hậu ô–tháng,
chỉ từ thứ đã biết vào ngày D. Huấn luyện bằng Python trên Windows, đọc bản xuất kết quả batch (`data/app/o_ngay` = HDFS `/co_vetinh/o_ngay`,
`diem_chay` = HDFS `firms`). Lúc chạy thật lấy CO NRTI do consumer Spark gom, FIRMS 24 giờ và dự báo thời tiết Open-Meteo; dùng mô hình nếu nó hơn
mốc tốt nhất trên test 2025, không thì dùng mốc đó. Dự báo tự chạy lại sau mỗi lượt bay thật mới (`demo_stream.sh bat_that`).

## So với gì

| Phương án | Ưu | Nhược | Số đo (nếu có) |
|---|---|---|---|
| Spark MLlib GBT trên YARN (như GĐ05) | cùng khung Spark | cụm đang chạy streaming dữ liệu thật, WSL còn ~2 GB; mỗi lần thử 5–10 phút; không cần cho bảng ~0,44 triệu dòng mỗi tầm | GĐ05: GBT 263 s cho 145 nghìn dòng |
| **HistGradientBoosting trên Windows** | dựng đặc trưng + huấn luyện 3 tầm × 2 biến thể trong 93 s; không đụng cụm đang demo | ngoài Spark; cần Python có scikit-learn (Python 3.13 trên máy demo) | `thoi_gian` 93,5 s, `thoi_gian_huan_luyen` 11,7–12,9 s mỗi tầm |
| Thời tiết D+h lúc huấn luyện = Historical Forecast API | gần với lúc chạy thật | tải lại 137 điểm × 2 năm ≈ 7.000 lượt (quá hạn mức 5.000/giờ của bản miễn phí) | |
| **Thời tiết D+h lúc huấn luyện = số đo ERA5 đã có** | có sẵn trong `o_ngay` | số đo lạc quan hơn lúc chạy thật | bỏ hẳn thời tiết: RMSE tăng 1,5% / 0,9% / 3,8% (h = 1/2/3); đó là trần của phần lạc quan |
| Khí hậu cho dòng train = trung bình tháng 2024 có chứa chính ngày đích | đơn giản | mô hình tin khí hậu quá mức (trong mẫu), thua mốc "giữ CO gần nhất" ở h = 3 | `du_bao_khi_hau_trong_mau`: hơn mốc 9,9% / 2,7% / **−4,7%** |
| **Khí hậu cho dòng train bỏ ±7 ngày quanh ngày đích** | dòng train "chưa thấy" số đo đích, giống test | khí hậu train nhiễu hơn một chút | `du_bao`: hơn mốc **13,4% / 4,4% / 2,2%** |
| Mốc: giữ CO gần nhất / khí hậu ô–tháng / khí hậu + k × độ lệch hôm nay | dễ hiểu, không học | | RMSE h = 1: 0,00588 / 0,00708 / 0,00568 |

## Vì sao
- Mô hình hơn mốc tốt nhất ở cả ba tầm trên toàn bộ 2025 (443.412 ô–ngày): RMSE 0,00492 so với 0,00568 (h = 1), 0,00585 so với 0,00612 (h = 2),
  0,00624 so với 0,00638 (h = 3). Phần hơn giảm nhanh theo tầm nên dashboard ghi rõ độ tin cậy giảm.
- Khí hậu bỏ cửa sổ cho kết quả test tốt hơn ở cả ba tầm và sửa được việc thua mốc ở h = 3; cả hai cách đều có trong `metrics/so_do.jsonl`.
- FIRMS lúc huấn luyện là file theo quốc gia (chỉ điểm trong VN), còn file 24 giờ phủ cả khung có Lào, Campuchia (2.487 điểm so với 321 điểm trong VN lúc
  12:38 18/12). Lần chạy thử đầu chưa lọc nên dự báo cả nước 0,0461 mol/m², 1.527/2.787 ô vượt P95; đã bỏ lần đó (`du_bao_bo/`), lọc theo ô có đất liền VN
  (99,9% điểm lúc huấn luyện nằm trong các ô này), dự báo về 0,0430 mol/m², sát số đo 17/12 (0,0421).
- Lúc chạy thật dùng khí hậu ô–tháng 2024–2025 (cùng giai đoạn với ngưỡng P95, mỗi ô–tháng gấp đôi số quan sát); lúc test dùng 2024 để giữ ngoài mẫu.

## Lệch đề xuất không
Có, phần mở rộng. Slide đề xuất chỉ nêu dự báo theo vùng là hướng phát triển; đây là dự báo theo ô 1–3 ngày, thêm sau khi chủ hỏi. Huấn luyện chạy bằng Python
thay vì Spark MLlib (lý do ở trên); dữ liệu vào vẫn là kết quả batch của HDFS, CO thật vẫn đi qua Kafka + Spark Structured Streaming.

## Khi nào xem lại
- Khi đã đủ vài chục ngày đối chiếu dự báo với số đo thật (`du_bao_doi_chieu.json`) mà RMSE thật lớn hơn RMSE test quá 30%: kiểm lại lệch thời tiết dự báo / ERA5.
- Nếu cần bắt ô vượt P95: mô hình hiện kéo dự báo về mức trung bình, trên test chỉ bắt được 1,5–3,1% ô–ngày thật sự vượt (mốc giữ CO gần nhất 1,0–1,7%).
  Muốn cảnh báo sớm phải làm bài toán phân loại riêng.
- Khi có thêm năm dữ liệu (2026): huấn luyện lại 2024–2025, test 2026.
