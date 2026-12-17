# 02 · Thu thập dữ liệu 01/2024–12/2025

Người làm: Nhóm 4 (phần việc của Khải theo slide 5) · Bắt đầu: 2026-12-10 · Xong: 2026-12-10 · Kế hoạch: `docs/KE_HOACH.md` mục 5

## (a) Trước khi làm

**Chốt hướng gì.** Tải về `data/raw/` trên ổ F: ba nguồn cho 731 ngày (01/01/2024–31/12/2025), mỗi nguồn có danh sách theo dõi từng file
để chạy lại không tải trùng:

- Sentinel-5P CO bản OFFL qua NASA Harmony, chỉ lấy phần trong khung VN (QD-003), gửi job theo tháng.
- FIRMS: file năm theo nước VN, nguồn công khai không cần khoá (điều phối đã chốt: không có khoá thì dùng nguồn công khai;
  nếu lịch sử 2024–2025 bắt buộc phải có khoá thì dừng phần FIRMS và báo lại).
- Open-Meteo: thời tiết theo giờ tại các điểm lưới 0,5° trên đất liền VN (điều phối đã chốt 0,5°); CO mô hình CAMS ở lưới thưa hơn nếu API có lịch sử 2024.

Luôn giữ ổ F: còn trống ít nhất 5 GB.

**Các phương án đã so.**

| Việc | Phương án | Chọn? | Vì sao |
|---|---|---|---|
| Cắt S5P | A. Harmony cắt khung, giữ mọi biến / B. Harmony cắt khung + chỉ lấy ~10 biến cần / C. tải nguyên file | thử cả 3 trên 3 quỹ đạo rồi chọn | B có thể nhỏ hơn A nhiều vì 3 biến 50 lớp chiếm phần lớn file; cần xem Harmony có hỗ trợ không |
| Gửi job Harmony | từng quỹ đạo / theo tháng (một job nhiều quỹ đạo) | theo tháng, đo cả hai | ít job hơn, Harmony tự chạy song song |
| Lưới thời tiết | 0,5° / 0,25° | 0,5°; thử 0,25° cho 1 tháng nếu còn thời gian | đỡ quota Open-Meteo |
| CO mô hình CAMS | cùng lưới 0,5° / lưới 1° | 1° | chỉ dùng để so với vệ tinh, không cần dày; tiết kiệm quota |

**Input → output dự kiến (ước lượng, căn cứ ở KE_HOACH mục 3).**

| Nguồn | Input | Output | Bản ghi |
|---|---|---|---|
| S5P OFFL | 1.050 quỹ đạo | `data/raw/s5p/YYYY-MM/*.nc`, ~4,9 GB nếu giữ mọi biến, nhỏ hơn nhiều nếu cắt biến | ~9,1 triệu điểm ảnh có giá trị |
| FIRMS | 6 file CSV năm | `data/raw/firms/`, ~30 MB | ~241 nghìn điểm cháy |
| Open-Meteo thời tiết | ~110–130 điểm × 731 ngày | `data/raw/open_meteo/thoi_tiet/`, ~0,1–0,2 GB | ~2,3 triệu dòng giờ |
| Open-Meteo CAMS CO | ~35 điểm lưới 1° | `data/raw/open_meteo/cams/` | ~0,6 triệu dòng giờ |

**Kỳ vọng và vì sao.**

- Harmony cắt khung giảm dung lượng tải ≥ 95% so với tải nguyên file (đã đo 4,73 MB so với ~228 MB, tức ~2%).
- Cắt thêm biến (nếu được) nhỏ hơn cắt khung giữ mọi biến khoảng 5–10 lần: trong file mẫu, 3 biến 50 lớp chiếm khoảng 22 MB khi chưa nén,
  còn ~9 biến 2 chiều cần dùng chỉ khoảng 1,3 MB chưa nén (ước lượng từ kích thước mảng 317 × 116).
- Tải được ≥ 98% quỹ đạo trong danh sách CMR. Chưa có số đo tốc độ Harmony nên chưa đoán tổng thời gian; đo trên tháng đầu rồi tính.
- Open-Meteo: bản miễn phí 10.000 lượt/ngày, 5.000 lượt/giờ, 600 lượt/phút; yêu cầu dài ngày bị tính thành nhiều lượt. Đo số điểm × số lượt thật trên tháng đầu.

**Sẽ đo gì.** `so_quy_dao_cmr`, `so_quy_dao_tai_duoc`, `ti_le_du` (%), `dung_luong` (MB) theo tháng và nguồn, `giay_moi_quy_dao`, `so_lan_thu_lai`,
`thoi_gian_job_harmony` (s); thí nghiệm `cat_s5p` (A/B/C: MB/quỹ đạo, giây/quỹ đạo); FIRMS `so_dong` theo nguồn và năm;
Open-Meteo `so_diem`, `so_dong`, `thoi_gian_tai`, số lỗi 429; `o_dia_con_trong` trước và sau.

**Đạt khi.** ≥ 98% quỹ đạo CMR có file (phần thiếu ghi lý do); đủ 6 file FIRMS (hoặc dừng có lý do nếu bắt buộc khoá);
Open-Meteo đủ mọi điểm × 731 ngày; ổ F: còn ≥ 5 GB.

## (b) Đã làm gì

| Thời điểm (10/12/2026) | Việc | Lệnh / cách làm | Kết quả |
|---|---|---|---|
| 19:16–19:21 | Thí nghiệm cắt S5P A/B/C | `python pipeline/thu_thap/thi_nghiem_cat_s5p.py` (3 quỹ đạo 10–11/03/2024; file toàn cầu xoá ngay sau khi đo) | xem (c); chọn B (QD-006) |
| 19:19 | Tải FIRMS | `python pipeline/thu_thap/tai_firms.py` | 6 file, 241.457 điểm cháy, không cần khoá |
| 19:20 | Tải ranh giới GADM 4.1 (VN cấp 0 và 63 tỉnh) | `curl` vào `data/raw/ranh_gioi/` | 2 file zip 324 KB; dùng làm mặt nạ đất liền và bản đồ |
| 19:22 | Chọn điểm lưới thời tiết | `tai_open_meteo.py --chi-dem` | ô "chạm" đất liền: 189 điểm (0,5°) ~9.900 lượt gọi, vượt hạn mức ngày → đổi tiêu chí ô có ≥ 20% đất liền: **137 điểm** |
| 19:23 | Thử tải 1 tháng S5P theo job tháng | `tai_s5p.py --tu 2024-01 --den 2024-01` | job đạt 95% sau 2 phút rồi **kẹt ~9 phút** ở 2 quỹ đạo cuối |
| 19:24–20:32 | Tải thời tiết 0,5° | `tai_open_meteo.py --loai thoi_tiet --buoc 0.5` | 137 điểm, 2.403.528 dòng, 113,1 MB; nghỉ ~45 phút chờ hạn mức 5.000 lượt/giờ; 0 lỗi 429 |
| 19:27–19:33 | Sửa script tải S5P | tải dần file đã xong; job tháng đứng yên quá `--cho-ket` giây thì huỷ và lấy lẻ quỹ đạo thiếu | |
| 19:33–20:50 | Tải S5P 24 tháng | `tai_s5p.py --tu 2024-01 --den 2025-12 --song-song 4 --cho-ket 240` | 1.044 file trong 4.612 s; 78 quỹ đạo phải lấy lẻ |
| 19:42 | Huỷ job Harmony thừa | `POST /jobs/<id>/cancel` cho job tháng đã đủ file (của lần chạy bị dừng) | |
| 19:48 | Phát hiện file `S5P_RPRO` (bản xử lý lại) lẫn với `OFFL` | đếm theo số quỹ đạo | 0 quỹ đạo trùng; RPRO thay cho 5 quỹ đạo đầu 2024 |
| 23:21 | Tải lại quỹ đạo 42177 (lần đầu lỗi `'status'`) | job lẻ | thành công, 0,7 MB |
| 23:22 | Đếm điểm ảnh độc lập trên Windows | `kiem_ke_du_lieu.py --chi-raw --soi-diem-anh --giai-doan 02 --thi-nghiem kiem_ke_raw` | 7.987.247 điểm có giá trị CO (dùng đối chiếu ở GĐ03) |
| 23:21–23:26 | Tải CO mô hình CAMS lưới 1° | `tai_open_meteo.py --loai cams --buoc 1.0` | 42 điểm, 736.848 dòng, 17,6 MB, 259 s |

Khoảng 20:50–23:20 tạm dừng vì gián đoạn phiên làm việc, không do dữ liệu.

## (c) Số đo

Lần chạy (cột `lan_chay` trong `metrics/so_do.jsonl`, 10/12): `cat_s5p` 20261210-191735-7008 · `tai_firms` 20261210-191750-f206 ·
`tai_s5p` 20261210-193351-9d3e (lượt chính 19:38–20:50) và 20261210-232300-25ff (tải bù quỹ đạo 42177) ·
`tai_open_meteo` 20261210-192422-0d6a (thời tiết 0,5°) và 20261210-232143-f1ea (CAMS 1°) · `kiem_ke_raw` 20261210-232152-98ed · `tong_ket_s5p` 20261210-232212-6c9c.

**Thí nghiệm `cat_s5p`** (3 quỹ đạo, trung bình):

| Phương án | MB/quỹ đạo | Giây/quỹ đạo | Điểm ảnh có giá trị (3 quỹ đạo) |
|---|---|---|---|
| A. Harmony cắt khung, mọi biến | 1,43 | 33,7 | 2.666 / 1.789 / 441 |
| B. Harmony cắt khung + chỉ biến cần | 0,30 | 22,3 | 2.666 / 1.789 / 441 |
| C. Tải nguyên file toàn cầu | 226 | 8,1 | 2.666 / 1.789 / 441 |

**Tổng kết theo nguồn:**

| Nguồn | File | Dung lượng | Bản ghi | Thời gian | Ghi chú |
|---|---|---|---|---|---|
| S5P CO OFFL/RPRO (B) | 1.045 / 1.050 theo CMR | 488 MB | 7.987.247 điểm ảnh có giá trị; 6.518.835 qa > 0,5 | 4.612 s cho 24 tháng (mỗi tháng TB 631 s, trung vị 445 s) | 5 quỹ đạo chỉ chạm mép khung, Harmony báo "No data in subsetted"; 729 ngày có dữ liệu |
| FIRMS | 6 | 18,5 MB | 241.457 (2024: 138.739; 2025: 102.718) | 108 s | đủ 01/01–31/12 cả hai năm |
| Open-Meteo thời tiết 0,5° | 137 | 113,1 MB | 2.403.528 (137 × 17.544 giờ) | 4.078 s | ~7.150 lượt gọi (tính theo quy tắc của Open-Meteo) |
| Open-Meteo CAMS CO 1° | 42 | 17,6 MB | 736.848 | 259 s | |
| GADM ranh giới | 2 | 324 KB (zip) | 1 + 63 vùng | | |

Độ tin cậy dữ liệu (Veracity) trên 2 năm: 14.150.799 điểm ảnh trong khung, 56,4% có giá trị CO, 46,1% dùng được (qa > 0,5);
trong số có giá trị, 81,6% đạt qa > 0,5.

Ổ đĩa: F: từ 20,2 GB còn 7,0 GB. Dữ liệu tải về chỉ ~0,64 GB; phần lớn là `F:\pagefile.sys` do Windows nới lên 19 GB khi thiếu RAM
và đĩa ảo WSL tăng 3 GB ở GĐ01.

## (d) Hình

![Dung lượng mỗi quỹ đạo theo cách lấy](../hinh/02-cat-s5p-dung-luong.png)
![Thời gian lấy mỗi quỹ đạo](../hinh/02-cat-s5p-thoi-gian.png)
![Số quỹ đạo CMR và số file tải được theo tháng](../hinh/02-s5p-du-quy-dao.png)
![Thời gian tải từng tháng](../hinh/02-s5p-thoi-gian-thang.png)
![Điểm cháy FIRMS theo năm và vệ tinh](../hinh/02-firms-so-diem-chay.png)

- Hình 1 dùng trục log: cách B nhỏ hơn tải nguyên file khoảng 750 lần.
- Hình 3: các cột gần như bằng nhau, chỉ lệch ở 06, 07, 08, 12/2025 (quỹ đạo không có điểm ảnh trong khung).
- Hình 4: tháng nào phải chờ Harmony lâu (cao nhất 1.569 s) là do quỹ đạo kẹt, không do dung lượng.

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Harmony cắt khung giảm dung lượng tải ≥ 95% so với tải nguyên file | B: 0,30 MB so với 226 MB (giảm 99,9%) | Đạt | |
| Cắt thêm biến nhỏ hơn cắt khung 5–10 lần | 4,8 lần | Đạt một phần | sát ngưỡng dưới; 3 quỹ đạo thử nhiều mây nên ít điểm ảnh |
| ≥ 98% quỹ đạo CMR có file | 1.045 / 1.050 = 99,5% | Đạt | 5 quỹ đạo thiếu là quỹ đạo rỗng, không phải lỗi tải |
| ~9,1 triệu điểm ảnh có giá trị (ước lượng GĐ00) | 7.987.247 | Đạt một phần | thấp hơn 12%: 14 ngày mẫu ở GĐ00 trung bình 12.480 điểm/ngày, cả 2 năm chỉ 10.957 điểm/ngày |
| Dung lượng S5P ~4,9 GB (nếu giữ mọi biến) | 488 MB | Đạt | nhờ cắt biến (QD-006), nhỏ hơn dự kiến 10 lần |
| FIRMS ~241 nghìn dòng, ~30 MB | 241.457 dòng, 18,5 MB | Đạt | |
| Open-Meteo đủ mọi điểm × 731 ngày, ~2,3 triệu dòng | 137 điểm, 2.403.528 dòng | Đạt | |
| Ổ F: luôn còn ≥ 5 GB | thấp nhất 6,98 GB | Đạt | |

## (f) Bài học, việc tiếp

- Harmony xử lý 90–95% một tháng trong 2 phút nhưng hay kẹt vài quỹ đạo cuối tới 9 phút. Cách chữa hiệu quả: chờ 4 phút rồi huỷ job tháng, lấy lẻ phần thiếu (mỗi job lẻ 15–30 s).
- Collection S5P CO v2 có cả `OFFL` và `RPRO`; phải đếm theo số quỹ đạo để chắc không trùng.
- Mạng ở đây rất nhanh (tải nguyên file 226 MB trong ~5–15 s) nhưng vẫn chọn cắt ở nguồn vì đĩa và RAM mới là chỗ hẹp.
- Hạn mức Open-Meteo quyết định lưới thời tiết: lấy ô có ≥ 20% đất liền thay vì mọi ô chạm đất liền (189 → 137 điểm).
- Chưa chạy thí nghiệm lưới thời tiết 0,25° cho 1 tháng (điều phối cho phép bỏ nếu thiếu thời gian): lượt gọi đã dùng ~9.350/10.000 trong 24 giờ.
- Việc tiếp: GĐ03 (đã bắt đầu song song).
