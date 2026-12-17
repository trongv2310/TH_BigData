# 05 · Phân tích và học máy

Người làm: Nhóm 4 (phần việc của Trọng theo slide 5) · Bắt đầu: 2026-12-11 · Xong: 2026-12-11 · Kế hoạch: `docs/KE_HOACH.md` mục 8

## (a) Trước khi làm

**Chốt hướng gì.** Một job Spark `pipeline/jobs/phan_tich_05.py` với 4 phần, đọc `o_ngay`, `firms` trên HDFS, ghi kết quả ra `/co_vetinh/output/gd05/`,
số đo vào `metrics/`, bảng cho app vào `data/app/`. Hạn nộp đã rút về tuần sau nên chỉ giữ so sánh đáng đưa vào báo cáo (điều phối chốt).

1. **Tương quan CO – điểm cháy có trễ.** Độ lệch CO của ô–ngày so với trung bình cùng ô cùng tháng, so với số điểm cháy trong 3×3 ô quanh
   (lấy từ bảng `firms` đầy đủ, không chỉ ô có CO) cùng ngày, trễ 1 ngày, trễ 2 ngày; tách mùa khô/mưa và vùng. Spark `corr` (Pearson).
2. **K-Means phân cụm ô.** Mỗi ô một vector 12 giá trị CO trung bình theo tháng (chuẩn hoá) + mật độ điểm cháy; k = 2…8 chọn theo silhouette.
   So thêm Bisecting K-Means ở k tốt nhất (chi phí thấp).
3. **Hồi quy ước lượng CO ô–ngày.** GBT (Gradient-Boosted Trees) so với 2 mốc: khí hậu ô–tháng (trung bình 2024 áp cho 2025) và Linear Regression.
   Huấn luyện 2024, kiểm tra 2025 (chia theo thời gian). Đặc trưng: điểm cháy (ô, 3×3, trễ 1–2 ngày), FRP, gió ECMWF u/v, thời tiết, sin/cos tháng, toạ độ, khí hậu ô–tháng.
4. **Ngưỡng P95 ô–tháng** cho cảnh báo GĐ06; ô–tháng dưới 10 quan sát dùng ngưỡng của vùng–tháng. Kiểm tra: ô–ngày vượt ngưỡng có điểm cháy gần (3×3, 0–2 ngày trước) nhiều hơn ô–ngày thường không.

**Các phương án đã so.**

| Việc | Phương án | Chọn? | Vì sao |
|---|---|---|---|
| Phân cụm | K-Means / Bisecting K-Means | K-Means chính, Bisecting đối chứng ở 1 giá trị k | điều phối cho bỏ Bisecting nếu thiếu giờ; ở 1 k thì rẻ |
| Hồi quy | khí hậu ô–tháng / Linear Regression / GBT | GBT; hai cái kia làm mốc | GBT bắt được tương tác cháy × gió × mùa |
| Chia dữ liệu | ngẫu nhiên / theo thời gian | theo thời gian (2024 → 2025) | ngẫu nhiên sẽ để ngày kề nhau rơi vào cả train và test, kết quả đẹp giả |
| Ngưỡng cảnh báo | P95 toàn quốc / P95 ô–tháng | P95 ô–tháng | mỗi nơi, mỗi mùa có mức nền khác nhau (Hà Nội mùa khô 0,058, ĐBSCL mùa mưa 0,026) |

**Input → output dự kiến.** Input: `o_ngay` 3.297.596 dòng, `firms` 241.457 dòng. Output: bảng tương quan vài chục dòng; nhãn cụm cho ~3.000–8.000 ô
(ô có dữ liệu cả 12 tháng); hồi quy train ~1,6 triệu / test ~1,7 triệu dòng (lấy mẫu train nếu chậm); bảng ngưỡng ≤ 11.248 × 12 ≈ 135 nghìn dòng.

**Kỳ vọng (giả thuyết, chưa có số).**

- Tương quan dương giữa độ lệch CO và điểm cháy 3×3, rõ nhất mùa khô ở Tây Bắc; trễ 0–1 ngày mạnh hơn trễ 2 ngày. Hệ số nhỏ (khoảng 0,1–0,3)
  vì CO còn do giao thông, công nghiệp và gió mang đi xa.
- K-Means tách được ít nhất: vùng núi phía Bắc (đỉnh mùa khô cao), đồng bằng Bắc Bộ (cao quanh năm), phía Nam (thấp, ít biến động).
- GBT có RMSE thấp hơn khí hậu ô–tháng; đạt khi giảm ít nhất 10%. Không đạt thì ghi đúng và phân tích.
- Ô–ngày vượt P95 có tỉ lệ có cháy gần cao hơn ô–ngày thường ít nhất 1,5 lần.

**Sẽ đo gì.** `tuong_quan` (r, n theo vùng × mùa × trễ); `kmeans` (silhouette theo k, thời gian huấn luyện); `hoi_quy` (RMSE, MAE, R² mỗi mô hình,
thời gian huấn luyện, độ quan trọng đặc trưng); `nguong_p95` (số ô–tháng, tỉ lệ dùng ngưỡng vùng, tỉ lệ có cháy gần ở ô vượt ngưỡng và ô thường).

**Đạt khi.** Có số cho cả 4 phần trên đủ 2 năm; kết quả lên HDFS và `data/app/`; ngưỡng P95 sẵn cho GĐ06.

## (b) Đã làm gì

| Thời điểm (11/12/2026) | Việc | Lệnh | Kết quả |
|---|---|---|---|
| 01:35 | Chạy job lần 1, 2 | `RAM_DRIVER=2g bash pipeline/infra/spark_nop.sh pipeline/jobs/phan_tich_05.py` | lỗi của chính code: tạo Column trước khi có SparkSession; biến vòng lặp `mua` trùng tên hàm. Sửa, quét lại trùng tên |
| 01:37–01:47 | Chạy lần 3 (4 phần) | như trên | tương quan 2 phút, K-Means 250 s, hồi quy 343 s (GBT 290 s), ngưỡng 20 s |
| 01:48 | Xuất bảng GĐ05 cho app | `xuat_cho_app.py --khong-o-ngay --chi …` | 8 bảng mới trong `data/app/` |
| 01:50 | Vẽ hình | `python pipeline/tools/ve_ket_qua_05.py` + `ghi_so_do.py ve` | 8 hình |

Hồi quy chỉ dùng ô–ngày có đủ thời tiết và khí hậu 2024 (ô chạm đất liền VN): train 30% mẫu của 2024 = 144.764 dòng, test toàn bộ 2025 = 472.969 dòng.
Lúc GBT chạy, WSL còn ~330 MB RAM trống; không lỗi.

## (c) Số đo

Lần chạy (cột `lan_chay` trong `metrics/so_do.jsonl`): lần đầu 20261211-013602-sh44048 (01:36–01:47) ·
chạy lại toàn bộ 20261211-042617-chay-tat-ca (04:43–04:52). Cả hai lần ghi đủ 4 thí nghiệm `tuong_quan`, `kmeans`, `hoi_quy`, `nguong`.
Bảng dưới ghi số của **lần chạy lại** (app đọc lần này); lần đầu để ở cột đối chiếu khi khác.

**Tương quan Pearson** giữa độ lệch CO (so với trung bình cùng ô cùng tháng) và log(1 + điểm cháy 3×3 ô):

| Vùng, mùa | Cùng ngày | Trễ 1 ngày | Trễ 2 ngày | n ô–ngày | CO khi có cháy / không cháy (cùng ngày) |
|---|---|---|---|---|---|
| Cả nước, cả năm | 0,071 | 0,093 | 0,099 | 896.628 | 0,0392 / 0,0343 |
| Cả nước, mùa khô | 0,083 | 0,125 | 0,130 | 321.798 | 0,0437 / 0,0430 |
| Cả nước, mùa mưa | 0,019 | 0,013 | 0,020 | 350.722 | 0,0291 / 0,0288 |
| Tây Bắc, mùa khô | 0,112 | 0,196 | **0,219** | 48.076 | 0,0517 / 0,0471 |
| Hà Nội, mùa khô | 0,143 | 0,149 | 0,184 | 2.006 | 0,0629 / 0,0581 |
| TP.HCM, mùa khô | 0,045 | 0,093 | 0,082 | 2.682 | 0,0404 / 0,0401 |
| ĐBSCL, mùa khô | 0,057 | 0,063 | 0,058 | 47.487 | 0,0386 / 0,0374 |

**K-Means** (3.226 ô chạm đất liền VN, 13 đặc trưng chuẩn hoá): silhouette cao nhất ở **k = 2 (0,717)** ở cả hai lần chạy; Bisecting K-Means ở k = 2 cũng 0,717.
Silhouette k = 3…8 lần chạy lại: 0,594 / 0,452 / 0,389 / 0,361 / 0,391 / 0,393 (lần đầu k = 4…8: 0,433 / 0,392 / 0,397 / 0,420 / 0,377;
K-Means khởi tạo ngẫu nhiên nên k lớn dao động, k = 2 và 3 không đổi). Số ô mỗi cụm dưới đây giống nhau ở hai lần.

| Cụm | Số ô | CO T3–T4 | CO T7–T8 | Điểm cháy/năm/ô | Ở đâu (bản đồ) |
|---|---|---|---|---|---|
| 0 | 1.850 | 0,042 / 0,040 | 0,025 / 0,026 | 43,5 | Tây Nguyên, Nam Trung Bộ, Nam Bộ, một phần vùng cao Tây Bắc |
| 1 | 1.376 | 0,059 / 0,058 | 0,029 / 0,031 | 29,1 | Đồng bằng, trung du Bắc Bộ và Bắc Trung Bộ |

**Hồi quy** (test = cả năm 2025):

| Mô hình | RMSE (mol/m²) | MAE | R² | Huấn luyện (s) | Lần đầu: RMSE / R² / giây |
|---|---|---|---|---|---|
| Khí hậu ô–tháng 2024 (mốc) | 0,00709 | 0,00535 | 0,500 | 0 | như lần chạy lại |
| Linear Regression | 0,00708 | 0,00536 | 0,502 | 2,2 | 0,00707 / 0,503 / 3,1 |
| GBT (40 cây, sâu 6) | **0,00700** | **0,00530** | **0,512** | 262,7 | 0,00700 / 0,512 / 290,1 |

Train 144.764 ô–ngày (mẫu 30% của 2024), test 472.969 ô–ngày 2025, giống nhau ở hai lần. GBT giảm RMSE 1,3% so với mốc ở cả hai lần.

Độ quan trọng đặc trưng của GBT (lần chạy lại): khí hậu ô–tháng 0,570; vĩ độ 0,042; nhiệt độ 0,042; gió u 0,040; độ ẩm 0,036; mùa (cos) 0,035; mây 0,033…;
các đặc trưng điểm cháy đều dưới 0,015 (lần đầu: khí hậu 0,563, điểm cháy dưới 0,02; thứ tự các đặc trưng nhỏ đổi chỗ vì chênh nhau rất ít).

**Ngưỡng P95 ô–tháng** (hai lần chạy như nhau; tương quan ở bảng trên cũng trùng tới 3 chữ số): 134.973 ô–tháng (đã lưu `/co_vetinh/output/nguong_p95` cho GĐ06). Trên ô ≥ 50% đất liền VN:
29.489 ô–ngày vượt ngưỡng (3,3%), trong đó 48,1% có điểm cháy gần (3×3 ô, 0–2 ngày trước); ô–ngày bình thường: 43,1%.
Ô–ngày vượt ngưỡng theo vùng: Tây Bắc 4.894, ĐBSCL 3.111, Hà Nội 222, TP.HCM 216, nơi khác 21.046.

## (d) Hình

![Tương quan theo vùng, mùa, độ trễ](../hinh/05-tuong-quan.png)
![Silhouette theo k](../hinh/05-silhouette.png)
![Bản đồ cụm](../hinh/05-ban-do-cum.png)
![Hồ sơ CO của từng cụm](../hinh/05-ho-so-cum.png)
![RMSE ba mô hình](../hinh/05-hoi-quy-rmse.png)
![Thực tế và ước lượng 2025](../hinh/05-thuc-te-du-doan.png)
![Độ quan trọng đặc trưng](../hinh/05-dac-trung.png)
![Ngưỡng P95 và điểm cháy](../hinh/05-nguong-chay.png)

Hình vẽ lại 11/12 sau lần chạy lại (số đo lấy bản mới nhất trong `metrics/so_do.jsonl`, bảng từ `data/ket_qua/gd05/`), khớp số app hiển thị.

- Tương quan: thanh dài nhất là Tây Bắc mùa khô, trễ 2 ngày; mùa mưa gần như bằng 0. Khói cháy cần 1–2 ngày để làm cột CO quanh đó tăng rõ.
- Silhouette: cao nhất ở k = 2 (0,717), tụt nhanh tới k = 4 (0,45) rồi đi ngang quanh 0,36–0,39; chia nhỏ hơn 2 cụm làm cụm kém tách.
- Bản đồ cụm chia đôi đất nước ở khoảng vĩ tuyến 16: phía Bắc CO cao hơn hẳn vào tháng 2–4.
- Hồ sơ cụm: cụm phía Bắc (cụm 1) lên đỉnh 0,059 mol/m² tháng 3, cao hơn cụm phía Nam (0,042) khoảng 40%; tháng 7–8 hai cụm gần nhau (0,025–0,031).
- RMSE ba mô hình: ba thanh gần bằng nhau (0,00709 / 0,00708 / 0,00700); GBT chỉ ngắn hơn mốc khí hậu 1,3%.
- Thực tế và ước lượng: GBT bám theo nhịp mùa nhưng không bắt được các đỉnh ngắn ngày.
- Độ quan trọng đặc trưng: khí hậu ô–tháng chiếm 0,57, mọi đặc trưng khác dưới 0,05; các đặc trưng điểm cháy nằm cuối bảng.
- Ngưỡng P95 và điểm cháy: hai cột 48,1% và 43,1% chênh nhau ít; có cháy gần chỉ làm khả năng vượt ngưỡng tăng nhẹ.

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Tương quan dương, khoảng 0,1–0,3, rõ nhất Tây Bắc mùa khô | dương; Tây Bắc mùa khô 0,11–0,22; cả nước 0,07–0,10 | Đạt | |
| Trễ 0–1 ngày mạnh hơn trễ 2 ngày | ở miền Bắc trễ 2 ngày mạnh nhất (0,219 so với 0,112) | Không | CO cột phản ứng chậm hơn dự đoán: khói tích tụ, gió mang đi rồi mới tăng rõ ở ô 0,1° |
| K-Means tách ≥ 3 nhóm (núi phía Bắc, đồng bằng Bắc Bộ, phía Nam) | silhouette chọn 2 cụm: Bắc / Nam | Đạt một phần | dữ liệu chia Bắc–Nam rất rõ; muốn tách nhỏ hơn phải chấp nhận silhouette thấp hơn (xem hình silhouette) |
| GBT giảm RMSE ≥ 10% so với khí hậu ô–tháng | giảm 1,3% (0,00709 → 0,00700) | Không | khí hậu ô–tháng đã giải thích 50%; phần còn lại có thể do khí tượng quy mô lớn và khói vận chuyển xa, không có trong đặc trưng tại chỗ (giả thuyết, chưa kiểm chứng) |
| Ô vượt P95 có cháy gần cao hơn ô thường ≥ 1,5 lần | 48,1% so với 43,1% (1,12 lần) | Không | điểm cháy 3×3 ô, 3 ngày phủ gần nửa số ô–ngày mùa khô nên phân biệt yếu; có thể nhiều đợt CO cao do khói từ ngoài khung (Lào, Myanmar), chưa kiểm chứng |

## (f) Bài học, việc tiếp

- Kết quả học máy khiêm tốn nhưng trung thực: điểm cháy tại chỗ chỉ giải thích một phần nhỏ CO cột; mùa và vị trí giải thích phần lớn.
  Trong báo cáo nên trình bày như một phát hiện, không chỉnh số.
- Hướng cải thiện (chưa làm vì hạn nộp): thêm điểm cháy vùng rộng hơn (gồm Lào, Campuchia, ngược hướng gió), trễ 3–5 ngày, đặc trưng gió hướng về ô;
  dự báo theo vùng thay vì từng ô.
- Hai lỗi lập trình gặp lần này đều do đặt tên (Column toàn cục, biến trùng tên hàm). Đã thêm bước quét trùng tên trước khi chạy.
- Ngưỡng P95 ô–tháng đã sẵn cho GĐ06. Việc tiếp: GĐ06 (thí nghiệm streaming đang chạy).
