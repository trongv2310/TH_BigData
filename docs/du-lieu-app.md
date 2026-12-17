# Dữ liệu cho app dashboard

Cập nhật: 2026-12-11 (sau GĐ06). Thư mục: `data/app/` (đường dẫn trong WSL: `/mnt/f/HK1_Nam04/TH_BigData/data/app/`).
Danh mục máy đọc được: `data/app/danh_muc.json`, gồm tên file, số dòng, kiểu cột, KB, nguồn và thời điểm cập nhật.

## Chạy lại

```
# trong WSL, khi cụm đang bật (bash pipeline/infra/bat.sh)
cd /mnt/f/HK1_Nam04/TH_BigData
bash pipeline/infra/spark_nop.sh pipeline/jobs/xuat_cho_app.py                    # mọi bảng (~2 phút)
bash pipeline/infra/spark_nop.sh pipeline/jobs/xuat_cho_app.py --chi co_ngay_vung # chỉ một số bảng
bash pipeline/infra/spark_nop.sh pipeline/jobs/xuat_cho_app.py --khong-o-ngay     # bỏ bảng lớn o_ngay
```

Job đọc các bảng trên HDFS `/co_vetinh/` (kết quả GĐ03–GĐ04), gom bảng nhỏ về rồi ghi Parquet (nén zstd).
Bảng dưới 30.000 dòng có thêm bản `.json` (mảng bản ghi) để app web đọc thẳng không cần thư viện Parquet.

## Quy ước chung

- **Ngày** là chuỗi `YYYY-MM-DD`. Với CO vệ tinh, `ngay` là ngày UTC của lần bay qua (~06:30 UTC, tức ~13:30 giờ VN, nên trùng ngày giờ VN).
  Với điểm cháy và thời tiết, `ngay`/`ngay_vn` là ngày giờ VN (UTC+7). `thoi_gian_utc` là timestamp UTC.
- **Tháng** là chuỗi `YYYY-MM`. Khoảng thời gian: 01/01/2024 – 31/12/2025.
- **Cột CO vệ tinh** (`co_*`): mol/m², cột khí CO cả bề dày khí quyển, chỉ dùng điểm ảnh qa > 0,5. Không phải nồng độ mặt đất;
  hiển thị là "cột CO", không gọi là "chất lượng không khí". Giá trị điển hình 0,02–0,07.
- **CO mô hình CAMS** (`co_cams_ugm3`): μg/m³ gần mặt đất, là đại lượng khác hẳn cột CO; chỉ để so xu hướng.
- **Lưới ô 0,1°**: `o_lat = floor((lat - 8,2) / 0,1)`, `o_lon = floor((lon - 102,1) / 0,1)`; tâm ô `lat_tam`, `lon_tam`. 152 × 74 ô (11.248 ô) trong khung lon 102,1–109,5, lat 8,2–23,4.
- **Vùng**: `vung_trong_tam` ∈ {Tây Bắc, Hà Nội, TP.HCM, ĐBSCL} hoặc rỗng; `vung` là 6 vùng kinh tế - xã hội; `tinh` theo 63 tỉnh GADM 4.1
  (trước sáp nhập 07/2025). "Cả nước" = các ô có ≥ 50% diện tích là đất liền VN (`ty_le_dat_vn >= 0.5`, 2.787 ô).
- **Bản đồ**: dùng `ranh_gioi_vn.geojson` vẽ đường biên; bản đồ nào cũng phải ghi chú *QĐ. Hoàng Sa (Việt Nam)* ở ~16,5°N 112°E và
  *QĐ. Trường Sa (Việt Nam)* ở ~10°N 114°E (nằm ngoài khung dữ liệu).
- Số đo hệ thống (thời gian, dung lượng, thí nghiệm…): app đọc thẳng `metrics/so_do.jsonl` (định dạng ở đầu `pipeline/tools/ghi_so_do.py`).

## Các file

| File | Dòng | Mô tả | Sinh từ |
|---|---|---|---|
| `co_ngay_vung` (.parquet, .json) | 3.306 | CO trung bình theo ngày, cả nước + 4 vùng trọng tâm | HDFS `o_ngay` |
| `co_thang_vung` (.parquet, .json) | 264 | CO theo tháng × vùng (4 vùng trọng tâm + cả nước; 6 vùng KT-XH) | `output/vung_thang`, `vung6_thang` |
| `luoi_thang.parquet` | 269.517 | ô 0,1° × tháng: CO trung bình, số ngày có dữ liệu (bản đồ theo tháng) | `o_ngay` |
| `luoi_mua` (.parquet, .json) | 22.498 | ô 0,1° × mùa khô (T1–4) / mùa mưa (T6–10) | `output/o_mua` |
| `diem_chay.parquet` | 241.457 | mọi điểm cháy FIRMS trong khung, có ô, tỉnh, vùng | `firms` |
| `chay_ngay_vung` (.parquet, .json) | 5.738 | số điểm cháy, tổng FRP theo ngày giờ VN × vùng | `firms` |
| `thoi_tiet_ngay.parquet` | 100.284 | thời tiết tóm tắt theo ngày, 137 điểm lưới 0,5° | `weather` |
| `cams_ngay.parquet` | 30.744 | CO mô hình CAMS trung bình ngày, 42 điểm lưới 1° | `cams_co` |
| `do_phu_ngay` (.parquet, .json) | 729 | số ô có CO dùng được mỗi ngày | `output/do_phu_ngay` |
| `ti_le_qa_thang` (.parquet, .json) | 24 | số điểm ảnh có giá trị và đạt qa theo tháng | `output/ti_le_qa_thang` |
| `o_luoi` (.parquet, .json) | 11.248 | bảng ô lưới: tâm ô, tỉ lệ đất liền VN, tỉnh, vùng | `o_luoi_0.1.csv` (`pipeline/tools/tao_o_luoi.py`) |
| `o_ngay/thang=YYYY-MM/*.parquet` | 3.297.596 | bảng ô–ngày đầy đủ, 106,6 MB | HDFS `/co_vetinh/o_ngay` (`jobs/xu_ly_o_ngay.py`) |
| `ranh_gioi_vn.geojson` | 1 | đường biên VN, GADM 4.1 | `data/raw/ranh_gioi/` |

### Cột

**co_ngay_vung**: `ngay`, `vung` (Cả nước / Tây Bắc / Hà Nội / TP.HCM / ĐBSCL), `co_tb` (mol/m², trung bình các ô có dữ liệu), `co_trung_vi`, `co_max`,
`so_o` (số ô có dữ liệu hôm đó), `so_diem_anh`, `so_diem_chay` (điểm cháy rơi vào ô có CO hôm đó), `mua_tb_mm` (mưa ngày, trung bình ô), `gio_tb_ms` (gió 10 m lúc 13:00 VN), `nhiet_do_tb_c`.
Ngày mây che kín một vùng thì không có dòng của vùng đó.

**co_thang_vung**: `thang`, `vung`, `loai_vung` (`trong_tam` gồm cả "Cả nước", hoặc `vung6`), `so_o_ngay`, `so_diem_anh`, `co_tb`, `co_p95` (phân vị 95 của CO ô–ngày), `so_diem_chay`, `mua_tb`, `gio_tb`
(ba cột cuối chỉ có ở `trong_tam`).

**luoi_thang**: `thang`, `o_lat`, `o_lon`, `lat_tam`, `lon_tam`, `co_tb`, `so_ngay_co_du_lieu`, `so_diem_anh`, `so_diem_chay`. Ghép `o_luoi` theo (`o_lat`, `o_lon`) để lấy tỉnh, vùng.

**luoi_mua**: `o_lat`, `o_lon`, `mua` (`kho` / `mua`), `co_tb`, `so_ngay`, `so_diem_chay`.

**diem_chay**: `lat`, `lon`, `thoi_gian_utc`, `ngay_vn`, `ve_tinh` (N = S-NPP, N20 = NOAA-20, Terra/Aqua), `cam_bien` (VIIRS/MODIS),
`do_tin_cay` (l/n/h; MODIS quy đổi: < 30 l, 30–80 n, > 80 h), `frp` (MW, công suất bức xạ lửa), `ngay_dem` (D/N), `nguon` (file FIRMS), `o_lat`, `o_lon`, `tinh`, `vung`, `vung_trong_tam` (rỗng nếu ngoài VN).

**chay_ngay_vung**: `ngay`, `vung`, `loai_vung` (`ca_nuoc` / `trong_tam` / `vung6`), `so_diem_chay`, `tong_frp`, `so_diem_chay_tin_cay` (n hoặc h). Chỉ điểm cháy trong đất liền VN.

**thoi_tiet_ngay**: `ngay`, `ma_diem`, `lat`, `lon` (tâm ô 0,5°), `nhiet_do_tb_c`, `nhiet_do_max_c`, `mua_mm` (tổng ngày), `do_am_tb` (%), `gio_tb_ms`, `may_tb` (% mây).

**cams_ngay**: `ngay`, `ma_diem`, `lat`, `lon` (tâm ô 1°), `co_cams_ugm3`.

**do_phu_ngay**: `ngay`, `so_o_co_du_lieu` (cả khung), `so_o_dat_vn` (ô ≥ 50% đất liền VN, tối đa 2.787), `diem_anh_tb_moi_o`.

**ti_le_qa_thang**: `thang`, `so_diem_co_gia_tri`, `so_qa_05` (qa > 0,5), `so_qa_07` (qa > 0,7).

**o_luoi**: `o_lat`, `o_lon`, `lat_tam`, `lon_tam`, `ty_le_dat_vn` (0–1), `tinh`, `vung`, `vung_trong_tam`.

**o_ngay**: khoá (`ngay`, `o_lat`, `o_lon`); CO: `co_tb`, `co_trung_vi`, `co_do_lech`, `so_diem_anh`, `co_hieu_chinh_tb` (bản khử sọc), `gio_u_tb`, `gio_v_tb` (gió ECMWF 10 m, m/s);
điểm cháy cùng ngày: `so_diem_chay`, `tong_frp`, `so_diem_chay_tin_cay`, `so_diem_chay_3x3`, `frp_3x3` (3×3 ô quanh, ~33 km);
thời tiết lúc 13:00 VN: `nhiet_do` (°C), `do_am` (%), `ap_suat` (hPa), `may` (%), `toc_do_gio` (m/s), `huong_gio` (độ), `mua_ngay` (mm, ngày giờ VN);
ô: `ty_le_dat_vn`, `tinh`, `vung`, `vung_trong_tam`; phân vùng `thang`. Chỉ có ô–ngày có CO dùng được.

## Kết quả GĐ05 (phân tích, học máy)

Sinh bởi `pipeline/jobs/phan_tich_05.py` (HDFS `/co_vetinh/output/gd05/`), xuất bằng `xuat_cho_app.py`. Tất cả có bản `.parquet`; bảng dưới 30.000 dòng có thêm `.json`.

| File | Dòng | Cột |
|---|---|---|
| `tuong_quan` | 45 | `vung` (Cả nước / 4 vùng), `mua` (`ca_nam` / `kho` T1–4 / `mua` T6–10), `tre_ngay` (0, 1, 2), `r` (Pearson giữa độ lệch CO so với TB ô–tháng và log(1 + điểm cháy 3×3 ô k ngày trước)), `n`, `ti_le_co_chay`, `co_khi_co_chay`, `co_khi_khong_chay` (mol/m²) |
| `cum_o` | 3.226 | `o_lat`, `o_lon`, `cum` (0 = CO thấp hơn: Tây Nguyên, Nam Bộ…; 1 = CO cao: Bắc Bộ, Bắc Trung Bộ), `co_t01`…`co_t12` (CO TB theo tháng), `chay_moi_nam`, `log_chay` |
| `cum_tom_tat` | 2 | `cum`, `so_o`, `chay_moi_nam_tb`, `co_t01`…`co_t12` |
| `hoi_quy_ket_qua` | 3 | `mo_hinh` (`khi_hau_o_thang`, `linear_regression`, `gbt`), `rmse`, `mae` (mol/m²), `r2`, `giay_huan_luyen`, `so_dong_train`, `so_dong_test` (test = cả năm 2025) |
| `hoi_quy_dac_trung` | 18 | `dac_trung`, `do_quan_trong` (GBT, tổng = 1) |
| `hoi_quy_vung_ngay` | 1.649 | `ngay` (2025), `vung`, `co_thuc_te`, `co_gbt` (ước lượng), `co_khi_hau` (TB ô–tháng 2024), `so_o`. Đây là "ước lượng" trên năm chưa dùng để huấn luyện, không phải dự báo tương lai |
| `nguong_p95` | 134.973 | `o_lat`, `o_lon`, `thang_trong_nam` (1–12), `nguong` (mol/m², ngưỡng cảnh báo), `so_quan_sat`, `nguon_nguong` (`o_thang` hoặc `vung_thang` khi < 10 quan sát), `p95_o`, `p95_vung`, `vung` |
| `bat_thuong_thang` | 109 | `thang`, `vung` (4 vùng trọng tâm hoặc `khác`), `so_o_ngay_vuot` (ô–ngày vượt P95), `ti_le_co_chay_gan` (có cháy 3×3 ô trong 0–2 ngày trước) |

## Streaming GĐ06 (`data/app/stream/`)

Consumer Spark Structured Streaming (`pipeline/stream/consumer_canh_bao.py`) **tự ghi thêm dòng** vào các file JSONL này mỗi micro-batch, nên app có thể đọc lại định kỳ
(ví dụ mỗi 10 s) để thấy cảnh báo mới. Bật/tắt demo: `bash pipeline/infra/demo_stream.sh bat|trang_thai|tat` (trong WSL).

| File | Nội dung |
|---|---|
| `stream/canh_bao.jsonl` | cảnh báo của demo. Mỗi dòng: `thoi_gian_canh_bao` (giờ VN, lúc ghi), `gio_quet_utc` (giờ vệ tinh quét), `quy_dao`, `o_lat`, `o_lon`, `lat_tam`, `lon_tam`, `co_tb` (mol/m², TB điểm ảnh qa > 0,5 của ô trong quỹ đạo), `nguong`, `vuot_pct` (% vượt ngưỡng), `so_diem`, `vung` (6 vùng), **`trong_vn`** (luôn `true` từ 11/12: chỉ cảnh báo ô có ≥ 50% đất liền VN, cùng mặt nạ với batch), **`ty_le_dat_vn`**, **`tinh`**, **`vung_trong_tam`** (Tây Bắc / Hà Nội / TP.HCM / ĐBSCL hoặc rỗng), `batch`, `phuong_an`, `do_tre_s` (giây từ lúc gửi tới lúc ghi) |
| `stream/so_do_stream.jsonl` | số đo mỗi micro-batch của demo: `thoi_diem`, `batch`, `trigger`, `phuong_an`, `so_ban_ghi`, `so_o_quy_dao`, `so_canh_bao` (sau mặt nạ VN), `so_vuot_nguong_moi_o` (kể cả ô biển, nước láng giềng), `chi_o_vn`, `giay_xu_ly`, `do_tre_tb_s`, `do_tre_p95_s`, `do_tre_max_s` |
| `stream/thi_nghiem/canh_bao.jsonl` | 20.461 cảnh báo của 3 lần thí nghiệm ngày 11/12 lúc 01:48 (mỗi lần phát lại 03/2025), **chưa lọc ô VN**; chưa có cột `phuong_an`, `trong_vn` |
| `stream/thi_nghiem/so_do_stream.jsonl` | 26 dòng số đo micro-batch của 3 lần thí nghiệm (`phuong_an` = `trigger_5s`, `trigger_30s`, `toi_da_5s`) |
| `stream/thi_nghiem/vn/canh_bao.jsonl`, `so_do_stream.jsonl` | lần thí nghiệm có mặt nạ đất liền VN (`trigger_5s_vn`, 11/12): 1.717 cảnh báo, 16 micro-batch |
| `stream/kiem_cheo_ngay.json` | kiểm chéo stream với batch theo ngày (ô đất liền VN): `ngay`, `canh_bao_batch`, `canh_bao_stream`, `chung`, `ty_le_khop_theo_batch` (%) |
| `stream/cu/*_truoc_mat_na_vn.jsonl` | cảnh báo và số đo của demo trước 11/12 (chưa lọc ô VN, 74,9% cảnh báo rơi ra biển hoặc nước láng giềng); giữ để đối chiếu |

Tổng kết thí nghiệm streaming (độ trễ, thông lượng) nằm trong `metrics/so_do.jsonl`, giai đoạn `06`, thí nghiệm `stream`.
Các file trên là của chế độ **phát lại** dữ liệu 03/2025 (`demo_stream.sh bat`). Chế độ dữ liệu thật ghi riêng vào `stream/nrt/` (mục dưới).

## Dữ liệu thật GĐ09 (`data/app/stream/nrt/`, QD-011)

Bật bằng `bash pipeline/infra/demo_stream.sh bat_that`. `stream/che_do.json` ghi chế độ đang chạy (`nrt`, `phat_lai`, `tat`). API: `/api/stream/nrt`, `/api/stream/nrt/map?orbit=<quỹ đạo>|day=YYYY-MM-DD&fires=true`.

| File | Ghi bởi | Nội dung |
|---|---|---|
| `granule.jsonl` | `producer_nrt.py` | mỗi granule NRTI đã gửi (cũng là danh sách chống gửi trùng): `ten`, `quy_dao`, `bat_dau`/`ket_thuc` (UTC), `san_xuat`, `cmr` (lúc có trên CMR), `chup_vn_tu`/`chup_vn_den` (giờ chụp phần trong khung VN), `phat_hien`, `tai_xong`, `gui_xong`, `nap_bu`, `so_diem`, `so_diem_qa`, `mb_tai`, `giay_tai`, `tre_nasa_phut` |
| `trang_thai.json` | `producer_nrt.py` | lần hỏi CMR gần nhất và kế tiếp, số granule, `luot_ke_tiep` (quỹ đạo, giờ chụp dự kiến UTC, căn cứ), `firms`, `loi_cuoi` |
| `firms_24h.json` | `producer_nrt.py` | điểm cháy FIRMS 24 giờ trong khung: `diem` = [lat, lon, giờ chụp UTC, vệ tinh, độ tin cậy, FRP MW], số điểm theo nguồn |
| `canh_bao.jsonl` | consumer | như cảnh báo phát lại, thêm `nguon` = `nrt`, `nap_bu`, `tre_nasa_s` (chụp → có trên CMR), `tre_he_thong_s` (có trên CMR → cảnh báo; rỗng nếu nạp bù), `tre_xu_ly_s` (producer thấy file → cảnh báo), `tre_tong_s` |
| `o_luot.jsonl` | consumer | mọi ô quỹ đạo × ô của dữ liệu thật mỗi micro-batch: `qd`, `ngay_vn`, `o_lat`, `o_lon`, `tong_co`, `so_diem`, `chup_utc`, `nguong`, `trong_vn`, `batch`; cộng `tong_co`/`so_diem` theo quỹ đạo × ô ra CO trung bình |
| `so_do_stream.jsonl` | consumer | số đo micro-batch như phát lại, thêm `tre_nasa_tb_s`, `tre_xu_ly_tb_s`, `tre_he_thong_tb_s`, `ti_le_nap_bu`, `granule` |

Tổng kết theo lượt bay và ghi số đo (giai đoạn `09`, thí nghiệm `du_lieu_that`): `python pipeline/tools/tong_ket_nrt.py [--ghi-so-do]`.
