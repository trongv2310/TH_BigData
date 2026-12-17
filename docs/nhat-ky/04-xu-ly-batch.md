# 04 · Xử lý batch bằng Spark: lọc, gộp lưới, ghép nguồn

Người làm: Nhóm 4 (phần việc của Trọng theo slide 5) · Bắt đầu: 2026-12-10 · Xong: 2026-12-11 · Kế hoạch: `docs/KE_HOACH.md` mục 7

## (a) Trước khi làm

**Chốt hướng gì.** Một job Spark (`pipeline/jobs/xu_ly_o_ngay.py`) đọc `s5p_co`, `firms`, `weather` trên HDFS, làm đúng ý slide 15
"gộp về chung lưới ô và khung giờ rồi mới ghép":

1. CO: lọc qa > 0,5 (QD-004), gán ô lưới 0,1° (QD-005), gộp theo ô–ngày: trung bình, trung vị, độ lệch, số điểm ảnh, gió ECMWF trung bình.
2. Điểm cháy: gán cùng ô, gộp theo ngày giờ VN: số lần phát hiện, tổng FRP, số điểm cháy trong 3×3 ô quanh (~33 km).
3. Thời tiết: mỗi ô 0,1° nằm trọn trong một ô 0,5° của lưới thời tiết (cùng gốc toạ độ), lấy giá trị lúc 06:00 UTC (13:00 giờ VN, gần giờ vệ tinh bay qua ~13:30) và tổng mưa trong ngày giờ VN.
4. Ghép 3 nguồn thành bảng `o_ngay` trên HDFS; thêm bảng ô lưới (`o_luoi`: ô nào thuộc đất liền VN, thuộc tỉnh nào, thuộc vùng nào) dựng từ ranh giới GADM.
5. Spark SQL: CO theo vùng (Tây Bắc, ĐBSCL, Hà Nội, TP.HCM, cả nước) × tháng; độ phủ; tỉ lệ điểm bị loại theo tháng.

**Các phương án đã so.**

| Việc | Phương án | Chọn? | Vì sao |
|---|---|---|---|
| Lưới | 0,05° / 0,1° / 0,25° | 0,1°; đo lại trên đủ 2 năm | QD-005 (đo thử 14 ngày) |
| Ngưỡng qa | 0,5 / 0,7 | 0,5 như NASA khuyên; đo cả 0,7 để biết số liệu nhạy thế nào | |
| Ghép thời tiết | nội suy / ô 0,5° chứa ô 0,1° | ô chứa | lưới thời tiết dựng cùng gốc nên mỗi ô 0,1° nằm trọn trong 1 ô 0,5°, phép ghép là khoá bằng nhau, không cần nội suy |
| `spark.sql.shuffle.partitions` | 200 (mặc định) / 48 / 12, mỗi mức bật và tắt AQE | đo cả 6 | |
| Số executor YARN | 1 / 2 / 3 (mỗi cái 1 core, 640 MB) và local[4] | đo cả 4 | 640 MB để 3 executor + ApplicationMaster vừa 4096 MB của NodeManager |

**Input → output dự kiến.** Input: `s5p_co` (~9,1 triệu dòng, ước lượng; đo thật ở GĐ03), `firms` 241.457 dòng, `weather` ~2,4 triệu dòng.
Output: `o_ngay` ~3,7 triệu dòng (5.129 ô có dữ liệu/ngày × 731, ước lượng GĐ00), phân vùng theo tháng; bảng tổng hợp vùng × tháng vài trăm dòng.

**Kỳ vọng và vì sao (ước lượng).**

- Job tạo `o_ngay` cho 2 năm dưới 5 phút trên YARN (đầu vào chỉ vài trăm MB, phép tính là lọc, gán ô, group by, join).
- Lọc qa > 0,5 giữ ~84% số điểm có giá trị (10.446 / 12.480 theo 14 ngày mẫu); mùa mưa thấp hơn mùa khô.
- Tắt AQE: 12–48 partition shuffle nhanh hơn 200 khoảng 20–50%; bật AQE: ba mức gần như nhau vì AQE tự gộp partition nhỏ.
- 2 executor nhanh hơn 1 khoảng 1,5 lần; 3 executor lợi thêm ít (cùng máy, cùng ổ đĩa).
- CO trung bình mùa khô (tháng 1–4) cao hơn mùa mưa (tháng 6–10), rõ nhất ở Tây Bắc (khảo sát: 0,040–0,048 so với 0,025–0,028 mol/m²).

**Sẽ đo gì.** `so_dong_vao`, `so_dong_sau_loc_qa`, `ti_le_giu_lai` (theo tháng), `so_o_co_du_lieu_tb_ngay`, `diem_anh_tb_moi_o`, `so_dong_o_ngay`,
`thoi_gian_job` (thí nghiệm `shuffle_partitions`, `so_executor`, 3 lần mỗi cấu hình), `co_tb` theo vùng × tháng.

**Đạt khi.** `o_ngay` có mọi ngày có dữ liệu; tổng `so_diem_anh` trong `o_ngay` bằng số dòng qa > 0,5 của `s5p_co`;
tổng số điểm cháy gán ô bằng số dòng FIRMS nằm trong khung; bảng vùng × tháng có trên HDFS và vẽ được.

## (b) Đã làm gì

| Thời điểm | Việc | Lệnh / cách làm | Kết quả |
|---|---|---|---|
| 10/12 19:40 | Dựng bảng ô lưới 0,1° từ GADM | `python pipeline/tools/tao_o_luoi.py` | 11.248 ô trong khung; 3.226 ô chạm đất liền VN, 2.787 ô có ≥ 50% đất liền; Tây Bắc 492 ô, ĐBSCL 417, Hà Nội 28, TP.HCM 21 (63 tỉnh theo GADM 4.1, trước sáp nhập 07/2025) |
| 10/12 23:45 | Tạo `o_ngay` + tổng hợp Spark SQL | `spark_nop.sh jobs/xu_ly_o_ngay.py --tong-hop` | 3.297.596 ô–ngày, 729 ngày, 78 s (cả tổng hợp: 133 s); `setrep 2` |
| 10/12 23:48 | Chạy lại với qa > 0,7 | `--qa 0.7 --ra …/thi_nghiem/o_ngay_qa07` | chỉ còn 7,9% điểm ảnh, 650 ngày có dữ liệu |
| 10/12 23:49 | Đo lại độ phân giải lưới trên đủ 2 năm | `spark_nop.sh jobs/do_luoi.py` | xem (c) |
| 10/12 23:52 | Phân bố qa | truy vấn đếm theo giá trị qa | qa chỉ có 4 mức (0; 0,4; 0,7; 1,0) |
| 10/12 23:53 | Vẽ kết quả | `python pipeline/tools/ve_ket_qua_04.py` (đọc `data/ket_qua/*.csv`) | 4 hình + bản đồ |
| 10/12 23:54–11/12 | Thí nghiệm hiệu năng | `infra/do_hieu_nang_04.sh` (LAP=3) | xem (c) |

Các bảng tổng hợp ghi ra cả HDFS (`/co_vetinh/output/vung_thang`, `vung6_thang`, `do_phu_ngay`, `o_mua`, `ti_le_qa_thang`) và CSV cục bộ `data/ket_qua/` để vẽ.

## (c) Số đo

Lần chạy (cột `lan_chay` trong `metrics/so_do.jsonl`): lần đầu 20261210-234758-sh77136 (`tao_o_ngay`, `ti_le_qa`, `co_vung_thang`, `do_phan_giai_luoi`) ·
20261210-235438-7e49 (`co_theo_mua`, `do_phu`) · 20261210-235453-7d0f (`phan_bo_qa`) ·
`shuffle_partitions` 20261210-235340-sh86818 (1 lần thử) và 20261211-010801-sh4169 (cùng `so_executor`) ·
chạy lại toàn bộ 20261211-042617-chay-tat-ca (`tao_o_ngay`, `ti_le_qa`, `co_vung_thang`; số dòng trùng lần đầu, xem nhật ký 06 mục (g)).

**Bảo toàn số liệu (`tao_o_ngay`)**

| Kiểm tra | Giá trị | Khớp |
|---|---|---|
| Dòng `s5p_co` (mọi điểm có giá trị CO) | 7.987.247 | |
| Sau lọc qa > 0,5 | 6.518.835 (81,6%) | |
| Tổng `so_diem_anh` trong `o_ngay` | 6.518.835 | bằng số sau lọc |
| Số ô–ngày | 3.297.596 (729 ngày, TB 4.523 ô/ngày, 1,98 điểm ảnh/ô) | |
| Điểm cháy FIRMS trong khung | 241.457 | |
| Điểm cháy rơi vào ô–ngày có CO | 162.259 (67,2%) | bằng phép đếm độc lập (join riêng) |

**Độ phân giải lưới trên đủ 2 năm (`do_phan_giai_luoi`)** so với đo thử 14 ngày ở GĐ00

| Lưới | Ô–ngày | Ô có dữ liệu/ngày | Điểm ảnh/ô | Ô chỉ 1 điểm | GĐ00 (14 ngày): điểm/ô, ô 1 điểm |
|---|---|---|---|---|---|
| 0,05° | 6.438.091 | 8.831 | 1,01 | 98,7% | 1,0; 99% |
| 0,1° | 3.297.596 | 4.523 | 1,98 | 25,9% | 2,0; 27% |
| 0,25° | 836.246 | 1.147 | 7,80 | 8,3% | 8,0; 9% |

**Ngưỡng qa và phân bố qa**

| | qa > 0,5 | qa > 0,7 |
|---|---|---|
| Điểm ảnh giữ lại | 6.518.835 (81,6%) | 634.917 (7,9%) |
| Ô–ngày | 3.297.596 | 386.068 |
| Ngày có dữ liệu | 729 | 650 |

qa chỉ nhận 4 giá trị: 0 (0,9%), 0,4 (17,4%), 0,7 (73,7%), 1,0 (7,9%). Tỉ lệ qa > 0,5 theo tháng dao động 76,3–86,2%.

**CO theo vùng và mùa (ô có ≥ 50% đất liền VN, mol/m²)**

| Vùng | Mùa khô (T1–T4) | Mùa mưa (T6–T10) | Khô / mưa | Tháng cao nhất | Điểm cháy trong ô–ngày có CO |
|---|---|---|---|---|---|
| Cả nước | 0,0430 | 0,0288 | 1,49 | 04/2024: 0,0491 | 154.938 |
| Tây Bắc | 0,0488 | 0,0304 | 1,61 | 04/2024: 0,0623 | 27.874 |
| Hà Nội | 0,0580 | 0,0355 | 1,63 | 04/2024: 0,0700 | 286 |
| TP.HCM | 0,0404 | 0,0273 | 1,48 | 01/2024: 0,0452 | 592 |
| ĐBSCL | 0,0379 | 0,0263 | 1,44 | 01/2024: 0,0404 | 27.536 |

Độ phủ: trung bình 1.230 / 2.787 ô đất liền VN có CO dùng được mỗi ngày (44,1%); ít nhất 33 ô, nhiều nhất 2.663 ô.

**Hiệu năng job tạo `o_ngay`** (thu gọn còn **1 lần mỗi cấu hình** vì hạn nộp; giữa các lần cùng cấu hình chênh tới ±20–30%,
ví dụ cấu hình mặc định đo 3 lần ở các thời điểm khác nhau: 78, 89, 92 s):

| Thí nghiệm | Cấu hình | Thời gian job (s) | Gồm cả khởi động YARN (s) |
|---|---|---|---|
| `shuffle_partitions` | 200, AQE bật (mặc định) | 89,0 | 107,2 |
| | 48, AQE bật | 78,8 | 97,1 |
| | 12, AQE bật | 84,5 (spark-submit báo lỗi lúc thoát, sau khi đã ghi xong) | |
| | 200, AQE tắt | **719,8** | 734,8 |
| | 48, AQE tắt | 127,2 | 142,8 |
| | 12, AQE tắt | **61,6** | 73,8 |
| `so_executor` (640 MB/executor) | 1 executor | 80,4 | 91,2 |
| | 2 executor | **56,9** | 73,1 |
| | 3 executor | 66,2 | 85,5 |
| | local[4] (không YARN) | 58,7 | 67,3 |

Vì sao tắt AQE với 200 partition chậm 8 lần: job ghi `o_ngay` phân vùng theo 24 tháng; mỗi task shuffle giữ dữ liệu của mọi tháng nên ghi
tới 200 file/tháng (~4.800 file nhỏ, ước tính). Bật AQE, Spark tự gộp partition nhỏ: bảng thật có 121 file (~5 file/tháng, đã đếm).

## (d) Hình

![CO theo tháng và vùng](../hinh/04-co-vung-thang.png)
![CO mùa khô và mùa mưa theo vùng](../hinh/04-co-mua-kho-mua-mua.png)
![Bản đồ CO theo mùa](../hinh/04-ban-do-co-mua.png)
![Điểm cháy theo tháng và vùng](../hinh/04-chay-vung-thang.png)
![Độ phủ theo ngày](../hinh/04-do-phu-ngay.png)
![Phân bố qa](../hinh/04-phan-bo-qa.png)
![Partition shuffle và AQE](../hinh/04-shuffle-partitions.png)
![Số executor](../hinh/04-so-executor.png)

- Đồ thị CO theo tháng: hai năm có cùng hình dạng, đỉnh tháng 3–4 ở miền Bắc, đáy tháng 7–9; Hà Nội luôn cao nhất.
- CO mùa khô và mùa mưa: vùng nào cột mùa khô cũng cao hơn mùa mưa 1,44–1,63 lần; Hà Nội cao nhất cả hai mùa (0,058 / 0,0355), ĐBSCL thấp nhất.
- Bản đồ: mùa khô cả nửa phía Bắc và vùng giáp Lào đậm màu; mùa mưa nhạt gần như đều cả nước. Hai quần đảo Hoàng Sa, Trường Sa được đánh dấu.
- Điểm cháy theo tháng: hai đỉnh rõ vào tháng 3–4/2024 (~23.000 lần) và 3/2025 (~20.000); ĐBSCL lên sớm (tháng 3), Tây Bắc muộn hơn (tháng 4); Hà Nội, TP.HCM gần như 0.
- Độ phủ: đường trung bình trượt khoảng 1.300–1.600 ô vào mùa khô, xuống ~1.000–1.100 ô vào tháng 6–9 (mây nhiều hơn); cuối 2024 có đợt thấp ~800 ô. Từng ngày dao động rất mạnh vì mỗi ngày chỉ có 1–2 quỹ đạo.
- Phân bố qa: chỉ có 4 cột (0; 0,4; 0,7; 1,0), cột 0,7 chiếm 73,7%. Vì vậy ngưỡng qa > 0,5 giữ 81,6% còn qa > 0,7 chỉ giữ 7,9%.
- Partition shuffle và AQE: cột "200, AQE tắt" cao vượt hẳn (720 s, gấp 8 lần khi bật AQE); khi bật AQE, ba mức partition chênh nhau trong tầm dao động đo.
- Số executor: 2 executor nhanh nhất (56,9 s); thêm executor thứ 3 lại chậm hơn (66,2 s), có thể do tranh RAM, CPU với 9 tiến trình HDFS, YARN trên cùng máy (xem (e)); local[4] gần bằng 2 executor.

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Job tạo `o_ngay` 2 năm dưới 5 phút trên YARN | 57–89 s (cấu hình hợp lý), 133 s kể cả các bảng tổng hợp | Đạt | |
| `o_ngay` ~3,7 triệu dòng | 3.297.596 | Đạt một phần | thấp hơn 11%, cùng lý do số điểm ảnh thấp hơn ước lượng ở GĐ02 |
| Bảo toàn: tổng điểm ảnh = số dòng qa > 0,5; điểm cháy khớp | 6.518.835 = 6.518.835; 162.259 = 162.259 | Đạt | |
| Tổng điểm cháy gán ô bằng số điểm cháy trong khung | 162.259 / 241.457 (67,2%) | Không | `o_ngay` chỉ có ô–ngày có CO; 32,8% điểm cháy rơi vào ô–ngày mây che. Không mất dữ liệu: GĐ05 lấy điểm cháy từ `firms` đầy đủ |
| Lọc qa > 0,5 giữ ~84% | 81,6% | Đạt | |
| Tắt AQE: 12–48 partition nhanh hơn 200 khoảng 20–50% | nhanh hơn 82–91% (720 → 127 / 62 s) | Đạt (vượt) | chi phí chính là số file ghi ra, lớn hơn nhiều so với chi phí lập lịch task mà kế hoạch tính |
| Bật AQE: ba mức partition gần như nhau | 79–89 s | Đạt | AQE tự gộp partition |
| 2 executor nhanh hơn 1 khoảng 1,5 lần; 3 lợi thêm ít | 1,41 lần; 3 executor chậm hơn 2 | Đạt một phần | executor thứ 3 tranh RAM/CPU với 9 tiến trình HDFS/YARN trên cùng máy |
| CO mùa khô cao hơn mùa mưa, rõ nhất ở Tây Bắc (0,040–0,048 so với 0,025–0,028) | cả nước 0,0430/0,0288 (1,49 lần); Tây Bắc 0,0488/0,0304; cao nhất Hà Nội 0,0580/0,0355 | Đạt | Hà Nội cao quanh năm, không chỉ mùa đốt |
| Độ phân giải 0,1° xác nhận trên 2 năm | 1,98 điểm ảnh/ô, 25,9% ô 1 điểm (đo thử: 2,0 và 27%) | Đạt | QD-005 giữ nguyên |

## (f) Bài học, việc tiếp

- qa của sản phẩm CO chỉ có 4 mức; "qa > 0,7" thực chất là "qa = 1,0" và chỉ còn 7,9% dữ liệu, không đủ phủ. Giữ ngưỡng 0,5 như NASA khuyên.
- Bài học hiệu năng đáng đưa vào báo cáo: với dữ liệu nhỏ, cái tốn là **số file ghi ra**, không phải tính toán. AQE (mặc định Spark 3.5) giải quyết tự động;
  ai tắt AQE thì phải tự đặt số partition nhỏ.
- Thí nghiệm hiệu năng chỉ chạy 1 lần mỗi cấu hình (thu gọn theo điều phối); chênh lệch dưới ~25% giữa hai cấu hình chưa đủ để kết luận.
- Phiên làm việc bị ngắt giữa lúc chạy thí nghiệm (máy khởi động lại); cụm bật lại bằng `bat.sh`, dữ liệu HDFS còn nguyên.
- Đã xuất dữ liệu cho app (`data/app/`, `docs/du-lieu-app.md`, `pipeline/jobs/xuat_cho_app.py`).
- Việc tiếp: GĐ05.
