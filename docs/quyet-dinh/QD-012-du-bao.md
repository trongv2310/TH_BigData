# QD-012: Dự báo cột CO ngày mai bằng HistGradientBoosting trên bản xuất batch, chạy thật sau mỗi lượt bay

Ngày: 2026-12-18 (sửa 20:25 cùng ngày: tầm dự báo chọn theo tiêu chí, từ 1–3 ngày còn 1 ngày) · Giai đoạn: 10 · Trạng thái: chốt

## Chọn gì
**Dự báo 1 ngày (ngày mai).** Tầm N chọn bằng tiêu chí viết trước khi chạy (nhật ký 10 mục a2): một tầm h đạt khi ACC của độ lệch so với khí hậu
≥ 0,6 **và** cận dưới khoảng tin cậy 95% (bootstrap theo ngày) của skill score so với mốc tốt nhất > 0; N là h lớn nhất mà mọi tầm ≤ N đều đạt.
Đánh giá h = 1…7 trên test 2025 cho ra **N = 1**. Mô hình là `HistGradientBoostingRegressor` (scikit-learn) học độ lệch của cột CO ô–ngày D+1 so với
khí hậu ô–tháng, chỉ từ thứ đã biết vào ngày D. `huan_luyen.py` tự tính N và ghi các tầm đạt vào mô hình; `chay_nrt.py` và dashboard đọc từ đó, không gõ tay. Huấn luyện bằng Python trên Windows, đọc bản xuất kết quả batch (`data/app/o_ngay` = HDFS `/co_vetinh/o_ngay`,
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

## Chọn tầm dự báo: tiêu chí và kết quả

**Câu trả lời ngắn khi bị hỏi:** "Chúng em đặt tiêu chí trước khi chạy: một tầm chỉ giữ nếu tương quan độ lệch ACC ≥ 0,6, mốc mà ECMWF dùng để đo
tầm dự báo còn kỹ năng, và chắc chắn hơn mốc tốt nhất (cận dưới khoảng tin cậy 95% của skill score > 0). Trên cả năm 2025, ngày mai đạt cả hai
(ACC 0,65; SS 0,25, khoảng 0,21–0,29). Sang +2 ngày ACC chỉ còn 0,50 vì độ lệch CO tắt nhanh, tự tương quan còn 0,57 sau 2 ngày và 0,49 sau 3 ngày,
nên chúng em chỉ dự báo ngày mai."

Thí nghiệm `chon_tam` (giai đoạn 10), test = 443.412 ô–ngày của 2025 (365 ngày đích), CI 95% bootstrap 2.000 lần theo ngày đích:

| Tầm | ACC mô hình (CI 95%) | ACC giữ CO gần nhất | SS so với mốc tốt nhất (CI 95%) | RMSE mô hình (mol/m²) | Đạt? |
|---|---|---|---|---|---|
| Ngày mai | **0,653** (0,613–0,691) | 0,533 | **0,250** (0,205–0,290) | 0,00492 | **đạt** |
| +2 | 0,502 (0,450–0,548) | 0,445 | 0,086 (0,032–0,141) | 0,00585 | ACC < 0,6 |
| +3 | 0,430 (0,373–0,485) | 0,389 | 0,044 (−0,010–0,095) | 0,00624 | cả hai không đạt |
| +4 | 0,364 (0,299–0,425) | 0,356 | −0,014 (−0,079–0,045) | 0,00661 | cả hai không đạt |
| +5 | 0,165 (0,086–0,244) | 0,331 | −0,245 (−0,341 đến −0,151) | 0,00753 | thua mốc |
| +6 | 0,169 (0,075–0,261) | 0,307 | −0,200 (−0,309 đến −0,099) | 0,00763 | thua mốc |
| +7 | 0,049 (−0,028–0,120) | 0,282 | −0,306 (−0,411 đến −0,220) | 0,00809 | thua mốc |

Tự tương quan độ lệch CO của cùng ô (2025): 0,644 / 0,567 / 0,487 / 0,420 / 0,386 / 0,355 / 0,326 với độ trễ 1…7 ngày.
ACC trung bình theo ngày (tính trên các ô của từng ngày rồi lấy trung bình, cách ECMWF hay báo) thấp hơn ACC gộp: 0,41 / 0,34 / 0,30 / 0,26 / 0,22 / 0,22 / 0,15,
vì ACC gộp có cả phần lệch chung của từng ngày; dùng cách nào thì cũng chỉ ngày mai đứng đầu, và cách theo ngày còn chặt hơn (không tầm nào qua 0,6).
Tiêu chí đã chốt trước là ACC gộp nên giữ N = 1; nếu dùng ACC theo ngày thì N = 0 (chỉ còn mốc), khi bị hỏi nói rõ điều này.

**Nguồn của ngưỡng 0,6.** Ngưỡng ACC 60% là quy ước lâu năm của ECMWF để đo tầm dự báo còn kỹ năng: các báo cáo kiểm định hằng năm của ECMWF
(Technical Memorandum "Verification statistics and evaluation of ECMWF forecasts in …") theo dõi tầm mà ACC của địa thế vị 500 hPa rơi xuống 60%;
từ khoảng 2011 ECMWF chuyển chỉ số chính sang ngưỡng 80% và ghi rằng xu hướng gần giống ngưỡng 60%. Nhóm xác nhận điều này qua kết quả tìm kiếm
trỏ tới các báo cáo đó và trang ECMWF Forecast User Guide mục 6.2.2 "Anomaly Correlation Coefficient"; lúc 18/12 không tải được bản gốc (trang ECMWF
từ chối kết nối, link PDF cũ báo 404) nên chưa trích nguyên văn. Khi trình bày nói là "quy ước thông dụng trong khí tượng, ECMWF dùng mốc 60%",
không nói là chuẩn riêng cho CO. Ngưỡng này đặt cho trường khí tượng, nhóm mượn cho cột CO; đó là một lựa chọn, có phương án đã bỏ dưới đây.

**Phương án chọn tầm đã bỏ.**

| Phương án | Vì sao bỏ |
|---|---|
| Đặt tay 1, 2, 3 ngày (bản đầu) | không có căn cứ, bị hỏi không trả lời được |
| Chỉ dùng "hơn mốc tốt nhất" (cận dưới SS > 0) | ra N = 2; nhưng ở +2 ngày mô hình chỉ hơn mốc 4,4% RMSE và độ lệch dự báo chỉ tương quan 0,50 với độ lệch thật, không đủ để đưa lên dashboard như một dự báo |
| Chỉ dùng ACC ≥ 0,6 | ra N = 1 như nhau, nhưng không kiểm được mô hình có hơn mốc rẻ tiền hay không (ở +5…+7 ngày mô hình thua cả mốc) |
| Ngưỡng ACC 0,5 | ra N = 2 (0,502 sát ngưỡng); chọn ngưỡng sau khi thấy số là tự chọn cho đẹp |
| ACC trung bình theo ngày | ra N = 0; đã báo kèm như số bổ trợ |

Thêm: từ +5 ngày mô hình thua cả khí hậu (SS −0,20 đến −0,31): độ lệch hôm nay gần như không còn thông tin, mô hình vẫn học các quan hệ của 2024
không lặp lại ở 2025. Đó là lý do không giữ thêm tầm "cho đẹp".

## Vì sao
- Mô hình hơn mốc tốt nhất ở h = 1…3 trên toàn bộ 2025 (443.412 ô–ngày): RMSE 0,00492 so với 0,00568 (h = 1), 0,00585 so với 0,00612 (h = 2),
  0,00624 so với 0,00638 (h = 3); từ h = 4 thua mốc. Chỉ h = 1 qua được tiêu chí chọn tầm ở trên.
- Khí hậu bỏ cửa sổ cho kết quả test tốt hơn ở cả ba tầm và sửa được việc thua mốc ở h = 3; cả hai cách đều có trong `metrics/so_do.jsonl`.
- FIRMS lúc huấn luyện là file theo quốc gia (chỉ điểm trong VN), còn file 24 giờ phủ cả khung có Lào, Campuchia (2.487 điểm so với 321 điểm trong VN lúc
  12:38 18/12). Lần chạy thử đầu chưa lọc nên dự báo cả nước 0,0461 mol/m², 1.527/2.787 ô vượt P95; đã bỏ lần đó (`du_bao_bo/`), lọc theo ô có đất liền VN
  (99,9% điểm lúc huấn luyện nằm trong các ô này), dự báo về 0,0430 mol/m², sát số đo 17/12 (0,0421).
- Lúc chạy thật dùng khí hậu ô–tháng 2024–2025 (cùng giai đoạn với ngưỡng P95, mỗi ô–tháng gấp đôi số quan sát); lúc test dùng 2024 để giữ ngoài mẫu.

## Lệch đề xuất không
Có, phần mở rộng. Slide đề xuất chỉ nêu dự báo theo vùng là hướng phát triển; đây là dự báo theo ô cho ngày mai, thêm sau khi chủ hỏi. Huấn luyện chạy bằng Python
thay vì Spark MLlib (lý do ở trên); dữ liệu vào vẫn là kết quả batch của HDFS, CO thật vẫn đi qua Kafka + Spark Structured Streaming.

## Khi nào xem lại
- Khi đã đủ vài chục ngày đối chiếu dự báo với số đo thật (`du_bao_doi_chieu.json`) mà RMSE thật lớn hơn RMSE test quá 30%: kiểm lại lệch thời tiết dự báo / ERA5.
- Nếu cần bắt ô vượt P95: mô hình hiện kéo dự báo về mức trung bình, trên test chỉ bắt được 1,5–3,1% ô–ngày thật sự vượt (mốc giữ CO gần nhất 1,0–1,7%).
  Muốn cảnh báo sớm phải làm bài toán phân loại riêng.
- Khi có thêm năm dữ liệu (2026): huấn luyện lại 2024–2025, test 2026, chạy lại tiêu chí chọn tầm (N có thể đổi; code tự đọc).
- Khi đọc được nguyên văn tài liệu ECMWF về ngưỡng 60%: thay đoạn "Nguồn của ngưỡng 0,6" bằng trích dẫn có số trang.
