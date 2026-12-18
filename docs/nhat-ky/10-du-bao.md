# 10 · Dự báo cột CO: chọn tầm theo tiêu chí, dự báo ngày mai

Người làm: Nhóm 4 · Bắt đầu: 2026-12-18 · Xong: 2026-12-18 · Kế hoạch: `docs/KE_HOACH.md` mục 8 (mở rộng phần học máy) · Quyết định: QD-012

## (a) Trước khi làm

**Chốt hướng gì.** GBT ở GĐ05 chỉ ước lượng CO ngày D từ thời tiết đo của chính ngày D, nên chưa dự báo được gì. Giai đoạn này làm mô hình
dự báo cột CO trung bình ô–ngày (ô 0,1°, ô ≥ 50% đất liền VN) cho ngày D+h, h = 1, 2, 3, chỉ dùng thứ đã biết vào ngày D:
CO đo gần nhất của ô (trong 3 ngày, kèm số ngày đã cũ), độ lệch so với khí hậu ô–tháng, độ lệch trung bình 3×3 ô, vùng ~1° và cả nước,
điểm cháy ngày D (ô, 3×3, vùng ~1°, cả khung), khí hậu ô–tháng của ngày D+h, sin/cos ngày trong năm, toạ độ, thời tiết ngày D+h.
Một mô hình cho mỗi h. Đọc bản xuất của batch (`data/app/o_ngay` = HDFS `/co_vetinh/o_ngay`, `diem_chay` = HDFS `firms`), train 2024, test 2025.
Sau đó chạy trên dữ liệu thật: CO NRTI mới nhất từ consumer, FIRMS 24 giờ, dự báo thời tiết Open-Meteo → dự báo từng ô cho 3 ngày tới.

**Các phương án đã so.**

| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|
| Spark MLlib GBT trên YARN (như GĐ05) | đúng khung Spark | cụm đang chạy streaming dữ liệu thật, WSL còn ~2 GB; mỗi lần thử mất 5–10 phút | không (QD-012) |
| scikit-learn HistGradientBoosting trên Windows, đọc bản xuất batch | bảng đặc trưng ~0,5 triệu dòng mỗi tầm, huấn luyện vài chục giây; không đụng cụm | ngoài Spark | chọn |
| Thời tiết D+h lúc huấn luyện: Historical Forecast API | gần với lúc chạy thật | tải lại 137 điểm × 2 năm ≈ 7.000 lượt gọi, quá hạn mức giờ (5.000) | không |
| Thời tiết D+h lúc huấn luyện: số đo ERA5 đã có trong `o_ngay` | có sẵn | lạc quan hơn thực tế | chọn, kèm thí nghiệm bỏ thời tiết để biết phần lạc quan tối đa |
| Mốc so sánh | giữ CO gần nhất / khí hậu ô–tháng / khí hậu + k × độ lệch hôm nay | | đo cả ba |

**Input → output dự kiến.** Input: `o_ngay` 3.297.596 ô–ngày (106,6 MB), `diem_chay` 241.457 điểm. Lưới dày 731 ngày × 152 × 74 ô (8,2 triệu ô, ~33 MB mỗi lớp float32).
Bảng học mỗi tầm (ước lượng): ô ≥ 50% đất VN ~3.300 ô × 365 ngày × ~40% ngày có số đo ≈ 0,45–0,5 triệu dòng mỗi năm.
Output: mô hình 3 tầm (`data/ket_qua/gd10/`), bảng đánh giá cho app, số đo giai đoạn 10, file dự báo thật `data/app/stream/nrt/du_bao*.json[l]`.

**Kỳ vọng và vì sao (ước lượng, chưa có số).**

- Ở GĐ05 khí hậu ô–tháng giải thích R² ≈ 0,50 CO cùng ngày. Độ lệch CO do khí tượng quy mô synop thường kéo dài 2–5 ngày, nên ở h = 1
  giữ độ lệch hôm nay (mốc trộn) sẽ hơn khí hậu khoảng 10–20% RMSE; tới h = 3 phần hơn còn ~5%.
- Giữ nguyên CO đo gần nhất (không quay về khí hậu) sẽ kém mốc trộn vì CO một ô một ngày nhiễu (sai số đo, mây che một phần).
- Mô hình hơn mốc tốt nhất 3–8% RMSE ở h = 1, ít hơn ở h = 3. Điểm cháy chỉ góp ít (GĐ05: các đặc trưng cháy < 0,015 độ quan trọng).
- Bỏ thời tiết D+h đi thì RMSE tăng dưới 2% (GĐ05: mỗi biến thời tiết ≤ 0,04 độ quan trọng). Nếu đúng vậy thì việc dùng thời tiết đo thay dự báo lúc huấn luyện chỉ làm số đo lạc quan rất ít.

**Sẽ đo gì, đo thế nào.** Thí nghiệm `du_bao`, giai đoạn 10: `rmse`, `mae`, `r2` cho từng phương án (`giu_co_gan_nhat`, `khi_hau_o_thang`,
`tron_khi_hau_do_lech`, `hgb`, `hgb_khong_thoi_tiet`) × nhãn `h=1|2|3`; `cai_thien_so_moc_tot_nhat` (%); số dòng train/test; thời gian huấn luyện.
Một lần chạy (mô hình có seed cố định). Với dự báo thật: thí nghiệm `du_bao_nrt` (số ô dự báo, thời gian chạy) và, khi có số đo của ngày đã dự báo, `rmse` dự báo vs thực tế.

**Đạt khi.** Có số đo ba tầm cho mô hình và ba mốc trên toàn bộ 2025; có một lần chạy thật với ngày mốc 18/12/2026 cho 19, 20, 21/12; dashboard hiện được.

### (a2) Bổ sung 18/12 20:12, trước lần chạy chọn tầm: dự báo bao nhiêu ngày

Tầm 1, 2, 3 ở trên là đặt tay. Từ đây tầm dự báo N chọn bằng tiêu chí dưới, viết trước khi chạy và không đổi sau khi thấy số.
Đánh giá trên test 2025 (train 2024, như trên) cho h = 1…7 ngày, cùng cách dựng đặc trưng, cùng siêu tham số, `random_state=7`.

1. **ACC** (anomaly correlation coefficient): hệ số tương quan Pearson giữa độ lệch dự báo (dự báo − khí hậu) và độ lệch thật (đo − khí hậu),
   gộp mọi ô–ngày test. Khí hậu là khí hậu ô–tháng 2024 của ngày đích (ngoài mẫu với test; dòng train vẫn dùng khí hậu bỏ ±7 ngày).
   **Đạt khi ACC ≥ 0,6.** Ngưỡng 60% là mốc ECMWF dùng lâu năm để đo tầm dự báo còn kỹ năng (tầm tại đó ACC của địa thế vị 500 hPa rơi xuống 60%);
   nguồn ghi ở QD-012. Ở đây áp quy ước đó cho cột CO, không phải chuẩn riêng cho CO.
2. **Skill score** SS = 1 − MSE_mô hình / MSE_mốc tốt nhất, mốc tốt nhất là mốc có MSE nhỏ nhất trong ba mốc (giữ CO gần nhất, khí hậu ô–tháng,
   khí hậu + k × độ lệch). **Khoảng tin cậy 95% bootstrap theo ngày**: lấy mẫu lại có hoàn lại 2.000 lần các ngày đích của 2025 (cả ngày, không theo ô,
   vì các ô cùng ngày tương quan), mỗi lần tính lại MSE mô hình và MSE ba mốc, lấy mốc nhỏ nhất của chính mẫu đó; khoảng phân vị 2,5–97,5%. **Đạt khi cận dưới > 0.**
3. **N = h lớn nhất mà mọi h ≤ N đều đạt cả (1) và (2).** N = 1 thì chỉ dự báo ngày mai, bỏ +2, +3.

Số đo bổ trợ để giải thích (không dùng để chọn): tự tương quan độ lệch CO theo độ trễ 1…7 ngày (cùng ô, ô ≥ 50% đất VN, năm 2025);
ACC của mốc giữ CO gần nhất; RMSE mỗi h; ACC trung bình theo ngày (tính trên không gian rồi lấy trung bình, cách ECMWF hay báo).

**Kỳ vọng (ước lượng từ số đã đo ở (c)).** Nếu độ lệch dự báo không thiên lệch thì ACC² ≈ 1 − MSE_mô hình / MSE_khí hậu:
h = 1: 1 − (0,00492/0,00708)² ≈ 0,52 → ACC ≈ 0,72; h = 2: ≈ 0,32 → ACC ≈ 0,56; h = 3: ≈ 0,22 → ACC ≈ 0,47. Hệ số trộn k giảm 0,525 → 0,378 → 0,274,
tức độ lệch "nhớ" được khoảng 2–3 ngày. Vậy ACC có thể qua 0,6 chỉ ở h = 1, sát ngưỡng ở h = 2. SS: ở h = 3 mô hình chỉ hơn mốc 2,2% RMSE (SS ≈ 0,04),
cận dưới có thể còn trên 0 tới h = 3–4 rồi về quanh 0. Dự kiến **N = 1, có thể 2**; ràng buộc chặt là ACC chứ không phải SS.
Huấn luyện thêm 4 tầm × 2 biến thể ≈ 4 × 25 s, không cần giảm mẫu.

## (b) Đã làm gì

| Thời điểm (18/12/2026) | Việc | Lệnh / cấu hình | Kết quả |
|---|---|---|---|
| 12:25 | Kiểm môi trường | `py -0p`; `wsl ... free -m` | Python 3.14 (app) không có scikit-learn; Python 3.13 có sẵn scikit-learn 1.7.2, không cần cài thêm. WSL còn ~2 GB, cụm đang chạy `bat_that` nên không chạy Spark MLlib (QD-012) |
| 12:28 | Huấn luyện lần đầu (thử, không ghi số đo) | `py -3.13 pipeline/du_bao/huan_luyen.py --khong-ghi-so-do` | 74 s. h = 3 mô hình thua mốc "giữ CO gần nhất" 4,7%. Nguyên nhân: khí hậu ô–tháng của dòng train tính trong chính năm 2024 có chứa ngày đích, mô hình học rằng độ lệch tắt nhanh |
| 12:30 | Sửa: khí hậu dòng train bỏ ±7 ngày quanh ngày đích (test vẫn dùng khí hậu 2024 ngoài mẫu) | `--khi-hau-train bo_cua_so` (mặc định) | hơn mốc 13,4% / 4,4% / 2,2% |
| 12:32 | Ghi số đo cả hai cách | `huan_luyen.py --khi-hau-train trong_mau --khong-luu`; `huan_luyen.py` | lần chạy `20261218-123238-3145` (thí nghiệm `du_bao_khi_hau_trong_mau` và `du_bao`), 93,5 s |
| 12:35 | Thêm khí hậu 2024–2025 cho lúc chạy thật, dựng lại mô hình (không ghi số đo lần hai, kết quả trùng từng chữ số vì `random_state=7`) | `huan_luyen.py --khong-ghi-so-do` | `data/ket_qua/gd10/mo_hinh.joblib` 3,5 MB |
| 12:36 | Chạy thật lần đầu (mốc 17/12) | `py -3.13 pipeline/du_bao/chay_nrt.py` | Lỗi nguồn: FIRMS 24 giờ phủ cả khung (2.487 điểm, có Lào, Campuchia), còn FIRMS lúc huấn luyện là file theo quốc gia (trung bình 139 điểm/ngày tháng 12). Dự báo cả nước 0,0461, 1.527/2.787 ô vượt P95. Bỏ lần chạy này (chuyển `du_bao_bo/`, xoá 7 dòng số đo của nó) |
| 12:38 | Sửa: chỉ giữ điểm cháy rơi vào ô có đất liền VN (99,9% điểm lúc huấn luyện nằm trong các ô này); chạy lại | như trên | 321 điểm trong VN; cả nước 0,0430 (đo 17/12: 0,0421), 745 ô vượt P95; 7,9 s |
| 12:39 | Nối vào streaming: `demo_stream.sh bat_that` bật `pipeline/du_bao/tu_dong.sh` (5 phút một lần gọi `chay_nrt.py --neu-co-luot-moi` bằng Python Windows qua WSL interop); `tat` dừng nó | `bash pipeline/du_bao/tu_dong.sh` (bật tay lần này để không khởi động lại cụm) | lần gọi qua WSL chạy được; vòng tự động chờ lượt bay mới |
| 14:47 | Chạy thật mốc 18/12 (lượt 18/12, quỹ đạo 47568, lúc 14:45 NASA chưa phát; CO gần nhất là lượt 17/12) | `py -3.13 pipeline/du_bao/chay_nrt.py --ngay-moc 2026-12-18` | dự báo 19, 20, 21/12; 7,4 s. Sửa mặc định của `chay_nrt.py`: mốc = hôm nay (giờ VN) khi dữ liệu thật mới nhất cách không quá 2 ngày, để vòng tự động không quay về mốc 17/12 |
| 15:51 | Vòng tự động thấy lượt 18/12 (quỹ đạo 47568, về lúc 15:48, xem nhật ký 09) và chạy lại mốc 18/12 | `pipeline/du_bao/tu_dong.sh` | dự báo mới cho 19–21/12; đối chiếu được dự báo 12:38 cho 18/12 với số đo |
| 12:40–12:50 | Dashboard: màn "Dự báo 1–3 ngày", API `/api/forecast`, `/api/forecast/map?h=`; 3 test API mới; Playwright tối/sáng × desktop/mobile | `python -m unittest discover -s app/tests`; `python app/tests/chup_man_hinh.py --pages du-bao` | 15/15 test đạt; 4 ảnh `docs/screenshots/app-du-bao-*.png` |
| 20:12 | Viết tiêu chí chọn tầm vào mục (a2) trước khi chạy | | |
| 20:13 | Sửa `huan_luyen.py`: tầm 1…7, ACC, SS kèm CI bootstrap theo ngày (2.000 lần), tự tương quan độ lệch, tự tính N và ghi các tầm đạt vào mô hình; `chay_nrt.py` đọc tầm từ mô hình | chạy thử `--khong-ghi-so-do --khong-luu` tới h = 2 rồi dừng | h = 1 ACC 0,653, h = 2 ACC 0,502 |
| 20:15 | Chạy thật, ghi số đo | `py -3.13 pipeline/du_bao/huan_luyen.py` | lần chạy `20261218-201513-3c05`, 253 s; **N = 1**; RMSE h = 1…3 trùng từng chữ số lần 12:32 |
| 20:20 | Chạy `chay_nrt.py` mốc 18/12 thì lỗi: biến tầm chọn `N` trùng tên với mảng ngưỡng P95 `N`, mô hình lưu ngưỡng là số 1. Đổi tên thành `N_TAM`, dựng lại mô hình không ghi số đo (cùng `random_state` nên cùng kết quả) | `huan_luyen.py --khong-ghi-so-do`; `chay_nrt.py --ngay-moc 2026-12-18` | 236 s, N = 1, mô hình chỉ còn tầm 1; dự báo 19/12 lúc 20:24 |
| 20:20 | Hình căn cứ | `python pipeline/tools/ve_ket_qua_10.py` | `docs/hinh/10-tam-du-bao.png` |
| 20:30 | Dashboard: màn Dự báo chỉ hiện các tầm đạt (N = 1 nên bỏ nút chọn tầm, ghi "Ngày mai"), khối "Vì sao 1 ngày" với ACC theo tầm và vạch 0,6; tệp tĩnh `/assets/*` và trang chủ trả `Cache-Control: no-cache` để trình duyệt không giữ `app.js` cũ | `python -m unittest app.tests.test_api` | lần đầu 15/16: test bản đồ dự báo đếm 959 ô vượt, file ghi 960 (một ô vượt ngưỡng chưa tới 10⁻⁶, mất khi làm tròn 6 chữ số). Sửa `chay_nrt.py` so trên số đã làm tròn, chạy lại mốc 18/12 → 16/16 đạt (thêm test header `no-cache`) |
| 20:28 | Khởi động lại app cổng 8765 (tắt tiến trình python đang nghe cổng, bật lại bằng WMI `Win32_Process.Create`); chụp lại màn Dự báo | `python app/tests/chup_man_hinh.py --pages du-bao`; `chup_minh_chung.py --chi app-du-bao` | `/`, `/assets/app.js`, `/api/forecast` trả 200, `Cache-Control: no-cache`; 4 ảnh `docs/screenshots/app-du-bao-*.png`, `docs/hinh/minh-chung/app-du-bao.png` |

## (c) Số đo

Lần chạy `20261218-123238-3145` (`python pipeline/tools/ghi_so_do.py xem --giai-doan 10`). Test = mọi ô–ngày có số đo của 2025 trên ô ≥ 50% đất liền VN
(443.412 dòng mỗi tầm); train 441.482 / 439.723 / 437.868 dòng. 80,6% / 77,9% / 80,1% dòng test có CO đo của ô trong 3 ngày trước mốc.

**RMSE (mol/m²) theo tầm**

| Phương án | h = 1 | h = 2 | h = 3 |
|---|---|---|---|
| Khí hậu ô–tháng 2024 | 0,00708 | 0,00708 | 0,00708 |
| Giữ CO đo gần nhất | 0,00588 | 0,00638 | 0,00674 |
| Khí hậu + k × độ lệch hôm nay (k = 0,525 / 0,378 / 0,274) | 0,00568 | 0,00612 | 0,00638 |
| HistGradientBoosting, bỏ thời tiết D+h | 0,00500 | 0,00591 | 0,00647 |
| **HistGradientBoosting** | **0,00492** | **0,00585** | **0,00624** |
| Hơn mốc tốt nhất (khí hậu + k × độ lệch) | 13,4% | 4,4% | 2,2% |
| Đối chứng: khí hậu dòng train tính trong mẫu (`du_bao_khi_hau_trong_mau`), hơn mốc tốt nhất | 9,9% | 2,7% | −4,7% |

**MAE / R²**: mô hình 0,00364 / 0,759 · 0,00429 / 0,659 · 0,00464 / 0,613; khí hậu 0,00534 / 0,502; mốc trộn 0,00420 / 0,679 · 0,00456 / 0,627 · 0,00477 / 0,595.

**RMSE của trung bình vùng theo ngày** (mô hình / mốc trộn), h = 1: cả nước 0,00271 / 0,00339; Hà Nội 0,00675 / 0,00760; TP.HCM 0,00383 / 0,00448;
Tây Bắc 0,00448 / 0,00535; ĐBSCL 0,00282 / 0,00330. h = 3: cả nước 0,00425 / 0,00434; Hà Nội 0,00824 / 0,00894.

**Ô vượt P95** (trên 2025, ô–ngày thật sự vượt / dự báo vượt): mô hình dự báo trúng 1,9% / 3,1% / 1,5% số ô–ngày thật sự vượt, đúng 7,4% / 6,5% / 2,5% số ô dự báo vượt;
giữ CO gần nhất: 1,7% / 1,1% / 1,0% và 2,1% / 1,4% / 1,0%.

**Thời gian**: dựng lưới + đặc trưng 4,9 s; huấn luyện 11,7–12,9 s mỗi tầm (bỏ thời tiết 8,7–10,8 s); cả lần chạy 93,5 s (Python 3.13, Windows).

**Chạy thật** (thí nghiệm `du_bao_nrt`; file `data/app/stream/nrt/du_bao/`, không ghi đè):

| Lần chạy | Mốc | CO gần nhất | FIRMS 24 giờ trong VN | Ngày đích | Cả nước | Hà Nội | TP.HCM | Tây Bắc | ĐBSCL | Ô vượt P95 / 2.787 |
|---|---|---|---|---|---|---|---|---|---|---|
| 18/12 12:38 | 17/12 | 17/12 (QĐ 47554) | 321 điểm | 18/12 | 0,0430 | 0,0538 | 0,0421 | 0,0422 | 0,0410 | 745 |
| | | | | 19/12 | 0,0428 | 0,0533 | 0,0429 | 0,0427 | 0,0414 | 687 |
| | | | | 20/12 | 0,0439 | 0,0573 | 0,0429 | 0,0436 | 0,0413 | 1.048 |
| 18/12 14:47 | 18/12 | 17/12 (cũ 1 ngày) | 118 điểm | 19/12 | 0,0439 | 0,0570 | 0,0430 | 0,0435 | 0,0417 | 1.052 |
| | | | | 20/12 | 0,0440 | 0,0567 | 0,0432 | 0,0437 | 0,0418 | 1.167 |
| | | | | 21/12 | 0,0439 | 0,0577 | 0,0430 | 0,0437 | 0,0411 | 1.057 |
| 18/12 15:51 | 18/12 | 18/12 (QĐ 47568, 439 ô đất liền) + 17/12 | 118 điểm | 19/12 | 0,0440 | 0,0569 | 0,0430 | 0,0440 | 0,0417 | 1.058 |
| | | | | 20/12 | 0,0438 | 0,0556 | 0,0431 | 0,0434 | 0,0418 | 1.127 |
| | | | | 21/12 | 0,0441 | 0,0581 | 0,0430 | 0,0440 | 0,0410 | 1.111 |
| 18/12 20:24 (sau chọn tầm, N = 1) | 18/12 | 18/12 (QĐ 47568, 47569) + 16–17/12 | 191 điểm | 19/12 | 0,0437 | 0,0563 | 0,0430 | 0,0439 | 0,0411 | 959 |

Số đo thật để so: cả nước 16/12 0,0408, 17/12 0,0421 mol/m² (ô ≥ 50% đất liền có số đo). Lần 12:39 chạy lại qua WSL (kiểm vòng tự động) ra đúng số của lần 12:38.
70 ô ven biển, biên giới không có điểm thời tiết 0,5° (lưới thời tiết chỉ lấy ô ≥ 20% đất liền); mô hình vẫn dự báo nhờ xử lý giá trị thiếu.
**Dự báo so với thực tế** (`data/app/stream/nrt/du_bao_doi_chieu.json`): dự báo phát lúc 12:38 ngày 18/12 (trước khi vệ tinh bay qua lúc 12:53) cho ngày 18/12,
so trên 439 ô đất liền có số đo của lượt 47568: RMSE 0,00427 mol/m², MAE 0,00344, lệch trung bình +0,00061; giữ CO gần nhất (17/12) trên cùng các ô: RMSE 0,00611.
Cả nước (cùng 439 ô) dự báo 0,0454, đo 0,0448; Tây Bắc (190 ô) 0,0423 so với 0,0435. Một ngày, một phần lượt bay (1 granule) nên chỉ là một điểm kiểm tra,
nhưng khớp với test 2025 (RMSE h = 1 là 0,00492, hơn giữ CO gần nhất 16%).

**Chọn tầm dự báo** (thí nghiệm `chon_tam`, lần chạy `20261218-201513-3c05`; test 443.412 ô–ngày, 365 ngày đích; CI 95% bootstrap 2.000 lần theo ngày):

| Tầm | ACC mô hình (CI 95%) | ACC giữ CO gần nhất | ACC trung bình theo ngày | SS so với mốc tốt nhất (CI 95%) | RMSE | Đạt? |
|---|---|---|---|---|---|---|
| Ngày mai | **0,653** (0,613–0,691) | 0,533 | 0,410 | **0,250** (0,205–0,290) | 0,00492 | **đạt** |
| +2 | 0,502 (0,450–0,548) | 0,445 | 0,335 | 0,086 (0,032–0,141) | 0,00585 | ACC < 0,6 |
| +3 | 0,430 (0,373–0,485) | 0,389 | 0,299 | 0,044 (−0,010–0,095) | 0,00624 | không |
| +4 | 0,364 (0,299–0,425) | 0,356 | 0,256 | −0,014 (−0,079–0,045) | 0,00661 | không |
| +5 | 0,165 (0,086–0,244) | 0,331 | 0,218 | −0,245 (−0,341 đến −0,151) | 0,00753 | không |
| +6 | 0,169 (0,075–0,261) | 0,307 | 0,219 | −0,200 (−0,309 đến −0,099) | 0,00763 | không |
| +7 | 0,049 (−0,028–0,120) | 0,282 | 0,154 | −0,306 (−0,411 đến −0,220) | 0,00809 | không |

Tầm chọn **N = 1**. Tự tương quan độ lệch CO (cùng ô, 2025) theo độ trễ 1…7 ngày: 0,644 / 0,567 / 0,487 / 0,420 / 0,386 / 0,355 / 0,326.
Mốc tốt nhất là khí hậu + k × độ lệch ở h = 1…6 (k = 0,525 / 0,378 / 0,274 / 0,197 / 0,127 / 0,043), khí hậu ở h = 7 (k = −0,072).
Mô hình hơn mốc tốt nhất 13,4% / 4,4% / 2,2% RMSE ở h = 1…3, thua 0,7% / 11,6% / 9,5% / 14,3% ở h = 4…7. Huấn luyện 12,9–18,3 s mỗi mô hình đủ đặc trưng (bỏ thời tiết 10,6–12,9 s), cả lần chạy 253 s gồm bootstrap; không cần giảm mẫu train.

**Chạy thật lại mốc 18/12 sau khi chọn tầm**: dòng 18/12 20:24 của bảng chạy thật ở trên (chỉ còn ngày đích 19/12; 5,8 s). Lần 20:24:17 trước đó đếm 960 ô vượt P95 trên số chưa làm tròn, app đếm trên số đã lưu (6 chữ số) ra 959; đã sửa `chay_nrt.py` so trên số đã làm tròn rồi chạy lại 20:24:51, hai lần cùng dự báo.

## (d) Hình

![RMSE theo tầm, ba mốc và mô hình](../hinh/10-rmse-theo-tam.png)
![Mô hình hơn mốc tốt nhất bao nhiêu phần trăm](../hinh/10-cai-thien-so-moc.png)

- RMSE theo tầm: cột khí hậu (vàng) cao bằng nhau ở cả ba tầm; các cột khác cao dần theo tầm và dồn sát cột khí hậu ở h = 3. Cột mô hình (cam) thấp nhất ở mọi tầm.
- Phần hơn mốc: 13,4% → 4,4% → 2,2%, tức sau 2–3 ngày phần lớn thông tin của hôm nay đã mất.

![Căn cứ chọn tầm dự báo: ACC và skill score theo tầm](../hinh/10-tam-du-bao.png)

- Trái: ACC mô hình (xanh, dải là CI 95%) chỉ trên vạch 0,6 ở ngày mai; đường tự tương quan độ lệch (xám) đi gần sát, tức mô hình gần như chỉ khai thác
  được phần "nhớ" của độ lệch. Từ +5 ngày ACC mô hình rơi dưới cả mốc giữ CO gần nhất.
- Phải: SS có cận dưới trên 0 ở ngày mai và +2 ngày; từ +3 ngày khoảng tin cậy chạm 0, từ +5 ngày nằm hẳn dưới 0.

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Mốc trộn hơn khí hậu 10–20% ở h = 1, ~5% ở h = 3 | 19,7% ở h = 1, 9,9% ở h = 3 | Đạt (vượt) | độ lệch CO bám lâu hơn dự đoán; một phần là cả năm 2025 lệch khỏi khí hậu 2024 |
| Giữ CO gần nhất kém mốc trộn | kém 3,5% / 4,2% / 5,6% | Đạt | CO một ô một ngày nhiễu, kéo một phần về khí hậu thì tốt hơn |
| Mô hình hơn mốc tốt nhất 3–8% ở h = 1, ít hơn ở h = 3 | 13,4% / 4,4% / 2,2% | Đạt (h = 1 vượt) | độ lệch vùng quanh và cả nước cho thêm thông tin mà mốc trộn (chỉ dùng ô) không có |
| Bỏ thời tiết D+h, RMSE tăng < 2% | 1,5% / 0,9% / 3,8% | Đạt một phần | ở h = 3 thời tiết quan trọng hơn vì độ lệch hôm nay đã mất phần lớn; nghĩa là ở h = 3 số test lạc quan nhiều nhất (tới ~4%) |
| (chưa đặt kỳ vọng) dự báo trúng ô vượt P95 | 1,5–3,1% | — | mô hình hồi quy kéo về mức trung bình; cảnh báo sớm cần mô hình phân loại riêng |
| (a2) ACC ≈ 0,72 / 0,56 / 0,47 ở h = 1 / 2 / 3 | 0,653 / 0,502 / 0,430 | Đạt một phần (thấp hơn ~0,06) | ước lượng giả định độ lệch dự báo không thiên lệch; có thể một phần MSE giảm là nhờ mô hình sửa lệch chung của năm 2025 so với khí hậu 2024, phần này ACC (tương quan) không tính |
| (a2) N = 1, có thể 2; ràng buộc chặt là ACC | N = 1; ACC chặn ở h = 2, SS chặn từ h = 3 | Đạt | |
| (a2) cận dưới SS còn trên 0 tới h = 3–4 | tới h = 2 | Không | phần hơn mốc ở h = 3 (2,2% RMSE) nhỏ hơn dao động giữa các ngày |
| (chưa đặt kỳ vọng) h = 5…7 | mô hình thua cả khí hậu 10–14% RMSE | — | độ lệch hôm nay gần như không còn thông tin; mô hình vẫn dựa vào quan hệ học từ 2024 không lặp lại ở 2025 |

## (f) Bài học, việc tiếp

- Khí hậu tính trong chính năm train là một kiểu rò rỉ khó thấy: không làm số test đẹp lên mà làm mô hình học sai (độ lệch tắt nhanh), nên thua mốc ở h = 3.
  Đo cả hai cách giúp thấy ngay.
- Nguồn lúc chạy thật phải giống nguồn lúc huấn luyện tới từng bộ lọc: FIRMS 24 giờ phủ cả khung làm số điểm cháy gấp ~8 lần và đẩy dự báo lên 7%.
- Lúc huấn luyện, thời tiết là số đo ERA5; muốn đo đúng phải lưu dự báo thời tiết hằng ngày (hoặc dùng Historical Forecast API khi có hạn mức).
- Tầm dự báo phải có tiêu chí viết trước: đặt tay 1–3 ngày thì +2, +3 ngày trông "vẫn hơn mốc" nhưng ACC chỉ 0,50 và 0,43.
  Tiêu chí hai vế (ACC và CI của SS) chặn được cả hai kiểu lỗi: tầm còn hơn mốc nhưng quá yếu, và tầm có ACC tạm được nhưng thua mốc rẻ tiền.
- ACC gộp và ACC trung bình theo ngày khác nhau nhiều (0,65 so với 0,41 ở ngày mai). Khi báo số phải nói đang dùng cách nào.
- Đặt tên biến một chữ cái (`N`) trong hàm dài dễ đè lên biến khác; lỗi chỉ lộ ra ở bước sau (`chay_nrt.py`). Ghi mô hình bằng tệp tạm rồi đổi tên
  để vòng dự báo tự động không đọc phải tệp đang ghi dở.
- Quyết định: QD-012.
