# 00 · Khảo sát lại, kiểm kê và lập kế hoạch

Người làm: Nhóm 4 · Bắt đầu: 2026-12-10 · Xong: 2026-12-10 · Kế hoạch: `docs/KE_HOACH.md`

Lượt này chỉ đọc, đo và viết kế hoạch. Không cài phần mềm, không chạy pipeline thật, không sửa dữ liệu gốc hay slide.

## (a) Trước khi làm

**Chốt hướng gì.** Đọc toàn bộ "spec" (slide đề xuất kèm lời thuyết trình, `data_check/report_*.md`, QD môn học, code đã có), kiểm kê dữ liệu và môi trường,
rồi viết kế hoạch chia giai đoạn bám đề xuất. Dựng sẵn khung nhật ký, file số đo và script ghi số đo để các giai đoạn sau chỉ việc dùng.

**Các phương án đã so.**

| Việc | Phương án | Chọn | Vì sao |
|---|---|---|---|
| Kiểm tra môi trường WSL | chỉ đọc cấu hình từ Windows / bật WSL chạy lệnh kiểm tra phiên bản rồi tắt / bật hẳn HDFS, YARN | bật WSL kiểm tra rồi tắt | biết chính xác phiên bản mà không khởi động dịch vụ nào; WSL được trả về trạng thái Stopped như ban đầu |
| Ước lượng dung lượng Parquet | lấy tỉ lệ nén "thường gặp" trên mạng / đo thử trên 14 ngày mẫu có sẵn | đo thử | không bịa số; dữ liệu vệ tinh nhiều cột số thực, tỉ lệ nén có thể khác hẳn dữ liệu bảng thông thường |
| Ước lượng độ phân giải lưới | lấy theo đề xuất (0,1°) / đo thử 3 mức trên dữ liệu mẫu | đo thử | quyết định lưới ảnh hưởng mọi bước sau, nên cần số |
| Lưu số đo | JSONL / CSV / SQLite | JSONL | xem `docs/quyet-dinh/QD-002-so-do-jsonl.md` |

**Kỳ vọng.** Dữ liệu có sẵn chỉ là mẫu khảo sát ngày 30/11 (~180 MB trong `data_check/samples`), FIRMS và Open-Meteo chưa tải về
(khảo sát 30/11 chỉ đọc HEAD và 100 KB đầu file). Môi trường WSL còn Hadoop, Spark, Kafka từ đồ án môn trước (theo ghi nhớ dự án).

**Sẽ đo gì.** Số file, dung lượng, khoảng thời gian theo nguồn và theo ngày/tháng; điểm ảnh trong khung VN và tỉ lệ dùng được theo ngày;
byte mỗi dòng theo định dạng; số ô có dữ liệu theo độ phân giải lưới; dung lượng ổ, RAM, phiên bản phần mềm.

**Đạt khi.** Mọi số trong kế hoạch là số đo hoặc ước lượng có căn cứ ghi rõ; có ít nhất 2 hình từ `metrics/so_do.jsonl`.

## (b) Đã làm gì

| Thời điểm (10/12/2026) | Việc | Lệnh / cách làm | Kết quả |
|---|---|---|---|
| chiều | Đọc slide đề xuất | `python-pptx` trích chữ + lời thuyết trình của 19 slide | file .pptx 19 slide (PDF 18 trang, xuất trước khi thêm slide phân công) |
| chiều | Đọc QD môn, `yeu-cau-mon.md`, `Requirement.txt`, bài thực hành tuần 2 (PDF 100 trang) | `python-docx`, `pypdf` | 6 tiêu chí, thang điểm; tuần 2: Hadoop 3.x pseudo-distributed, Spark 3.5.8 on YARN, NodeManager 4096 MB / 2 vcore |
| chiều | Đọc báo cáo và script khảo sát | `data_check/*.py`, `report_*.md` | số liệu căn cứ ở `KE_HOACH.md` mục 3 |
| chiều | Soi cấu trúc file .nc | h5py liệt kê biến | file OFFL đã cắt: 317 × 116 điểm/quỹ đạo, 50 lớp cho averaging kernel; file NRT nguyên: 373 × 215; có sẵn gió ECMWF 10 m; `qa_value` lưu số nguyên 0–100 kèm `scale_factor` 0,01 |
| chiều | Kiểm tra Windows | `java -version`, `where`, `Get-PSDrive`, `Get-CimInstance` | bảng môi trường ở (c) |
| chiều | Kiểm tra WSL | `wsl -d Ubuntu-22.04 -- bash <script kiểm tra>` rồi `wsl --terminate Ubuntu-22.04` | bảng môi trường ở (c); WSL trả về Stopped |
| 18:40 | Kiểm kê dữ liệu | `python pipeline/tools/kiem_ke_du_lieu.py --soi-diem-anh` | 148 số đo, khớp `report_co_pixels_20261130_1725.md` |
| 18:4x | Đo thử định dạng | `python pipeline/tools/uoc_luong_kich_thuoc.py` | 14 số đo |
| 18:4x | Đo thử lưới | `python pipeline/tools/uoc_luong_luoi.py` | 15 số đo |
| 18:5x | Ghi số đo môi trường | `ghi_nhieu(...)` trong `ghi_so_do.py` | 9 số đo |
| 18:5x | Vẽ hình | `ghi_so_do.py ve ...`, `ve_so_do_luong.py` | 6 hình trong `docs/hinh/` |

Script mới đều ở `pipeline/tools/`. Không động vào `data_check/`, `SlideDeXuat/` hay file có sẵn nào khác.
Không đọc nội dung các file khoá: chỉ kiểm tra `%USERPROFILE%\.earthdata_token` có tồn tại.

## (c) Số đo

Lần chạy (cột `lan_chay` trong `metrics/so_do.jsonl`, 10/12): `kiem_ke_du_lieu` 20261210-184048-2461 · `uoc_luong_kich_thuoc` 20261210-184126-0e4c ·
`uoc_luong_luoi` 20261210-184526-a089 · `moi_truong` 20261210-185146-ea23.

### Dữ liệu đang có (thí nghiệm `kiem_ke_du_lieu`)

| Nguồn | Số file | Dung lượng | Số ngày | Khoảng thời gian | Vị trí |
|---|---|---|---|---|---|
| S5P CO OFFL (đã cắt khung VN) | 20 | 94,6 MB | 14 | 15/01/2025 → 15/10/2025 | `data_check/samples/offl_*` |
| S5P CO NRT (nguyên file 5 phút) | 3 | 83,1 MB | 2 | 29/11/2026 → 30/11/2026 | `data_check/samples/nrt` |
| NASA FIRMS | 0 | 0 | 0 | chưa tải | |
| Open-Meteo | 0 | 0 | 0 | chưa tải | |

Trung bình 4,73 MB/file OFFL đã cắt (20 quỹ đạo), 27,7 MB/file NRT. 14 ngày OFFL: 8 ngày có 1 quỹ đạo, 6 ngày có 2.
Còn thiếu cho đồ án: toàn bộ 01/2024–12/2025 (1.050 quỹ đạo, mới có 20), toàn bộ FIRMS, toàn bộ Open-Meteo, file ranh giới hành chính VN; khoá FIRMS MAP_KEY (tuỳ chọn, vì FIRMS có file 24 giờ công khai).

Ngoài dữ liệu, thư mục gốc còn `ISO/` (11 GB, file cài CentOS) và `VirtualMachine/` (8,7 GB, máy ảo VMware) của bài thực hành khác.

### Điểm ảnh CO trong khung VN theo ngày

| Ngày | Nguồn | Trong khung | Có giá trị | qa > 0,5 | % dùng được | CO TB (mol/m²) |
|---|---|---|---|---|---|---|
| 2025-01-15 | OFFL | 20.388 | 14.066 | 13.025 | 64 | 0,0401 |
| 2025-02-15 | OFFL | 11.195 | 8.319 | 6.294 | 56 | 0,0459 |
| 2025-03-01 | OFFL | 20.721 | 16.545 | 12.486 | 60 | 0,0412 |
| 2025-03-15 | OFFL | 25.104 | 18.125 | 17.159 | 68 | 0,0432 |
| 2025-04-01 | OFFL | 29.908 | 18.651 | 15.220 | 51 | 0,0475 |
| 2025-04-15 | OFFL | 13.936 | 9.173 | 6.800 | 49 | 0,0367 |
| 2025-06-15 | OFFL | 28.368 | 17.973 | 14.030 | 49 | 0,0277 |
| 2025-07-01 | OFFL | 28.406 | 9.549 | 6.847 | 24 | 0,0263 |
| 2025-07-15 | OFFL | 16.503 | 7.423 | 6.405 | 39 | 0,0268 |
| 2025-08-01 | OFFL | 27.763 | 18.312 | 16.927 | 61 | 0,0274 |
| 2025-08-15 | OFFL | 9.911 | 858 | 398 | 4 | 0,0289 |
| 2025-09-01 | OFFL | 16.567 | 8.098 | 7.053 | 43 | 0,0261 |
| 2025-09-15 | OFFL | 13.648 | 9.004 | 7.397 | 54 | 0,0246 |
| 2025-10-15 | OFFL | 30.022 | 18.620 | 16.200 | 54 | 0,0258 |
| 2026-11-29 | NRT | 24.201 | 14.175 | 12.738 | 53 | 0,0404 |
| 2026-11-30 | NRT | 31.608 | 24.804 | 22.809 | 72 | 0,0395 |

Trung bình 14 ngày OFFL: 12.480 điểm có giá trị/ngày, 10.446 điểm qa > 0,5/ngày.

### Đo thử định dạng lưu (thí nghiệm `uoc_luong_kich_thuoc`)

174.716 dòng (mọi điểm có giá trị CO của 14 ngày OFFL), 9 cột theo lược đồ `s5p_co` dự kiến, ghi bằng pyarrow thành một file.

| Định dạng | MB | Byte/dòng | CSV gấp mấy lần |
|---|---|---|---|
| CSV | 16,94 | 101,6 | 1,00 |
| CSV gzip | 4,50 | 27,0 | 3,77 |
| Parquet không nén | 5,63 | 33,8 | 3,01 |
| Parquet snappy | 5,62 | 33,7 | 3,01 |
| Parquet gzip | 4,91 | 29,5 | 3,45 |
| Parquet zstd | 5,07 | 30,4 | 3,34 |

### Đo thử lưới (thí nghiệm `uoc_luong_luoi`)

| Lưới | Ô trong khung | Ô có dữ liệu/ngày | Điểm ảnh/ô | Ô chỉ 1 điểm | Ô–ngày 2 năm (ước lượng) |
|---|---|---|---|---|---|
| 0,05° | 44.992 | 10.326 | 1,0 | 99% | 7.548.410 |
| 0,1° | 11.248 | 5.129 | 2,0 | 27% | 3.749.142 |
| 0,25° | 1.830 | 1.219 | 8,0 | 9% | 891.402 |

### Môi trường (thí nghiệm `moi_truong` và kiểm tra tay)

Số liệu của riêng máy này, chỉ để trong nhật ký, không đưa vào phần hạn chế của báo cáo nhóm.

| Mục | Giá trị |
|---|---|
| Hệ điều hành | Windows 11 Home 10.0.26300 |
| CPU | Intel i7-12700H, 14 nhân / 20 luồng |
| RAM | 15,7 GB; lúc đo còn trống 1,3–1,9 GB |
| Ổ C: / F: còn trống | 7,5 GB / 20,4 GB |
| Java trên Windows | Temurin 21.0.10 trong PATH; `JAVA_HOME` = `F:\HK1_Nam04\BigData\jdk8` |
| Hadoop trên Windows | 3.3.6 ở `F:\HK1_Nam04\BigData\hadoop-3.3.6` (có winutils), `HADOOP_HOME` trỏ tới đây |
| Python trên Windows | 3.14.4 mặc định (có 3.12, 3.13); có h5py 3.16, numpy 2.4.4, pandas 3.0.2, pyarrow 24.0, matplotlib 3.10.9, cartopy 0.26, streamlit 1.58, requests 2.33; chưa có pyspark, netCDF4, xarray, scikit-learn |
| Docker | 29.8.2, Docker Desktop đang tắt; dữ liệu ở `F:\Docker\DockerDesktopWSL` (`docker_data.vhdx` 8,22 GB) |
| WSL | Ubuntu-22.04 (WSL2), lúc kiểm tra đang Stopped; đĩa ảo `F:\HK1_Nam04\BigData\WSL_Ubuntu\ext4.vhdx` 10,68 GB |
| Trong WSL | Ubuntu 22.04.5, 20 luồng, RAM 7.783 MB; Java 8 và 17 (mặc định 17.0.20.1); Python 3.10.12 |
| Hadoop trong WSL | 3.3.6 ở `~/hadoop`; `~/start-4nodes.sh` bật 4 DataNode; `dfs.replication` = 1; `yarn-site.xml` chưa cấu hình RAM/vcore; dữ liệu HDFS cũ 316 MB (đồ án môn trước) |
| Spark trong WSL | PySpark 3.5.1 (pip, thư mục người dùng); `spark-sql-kafka-0-10_2.12-3.5.1` đã có trong `~/.ivy2/jars` |
| Kafka trong WSL | 2.13-4.1.2 (KRaft) ở `~/kafka`, dữ liệu `~/kafka-data` 201 MB |
| Airflow trong WSL | 3.3.2 |
| Thư viện Python trong WSL | có numpy 2.2.6, kafka-python 2.2.3, fastapi; chưa có h5py, pandas, pyarrow, matplotlib, netCDF4, xarray, scikit-learn |
| sudo trong WSL | không hỏi mật khẩu |
| Khoá, tài khoản | `~/.earthdata_token` có (không đọc nội dung); không có `.netrc`; chưa có biến `FIRMS_MAP_KEY` |

## (d) Hình

- `docs/hinh/luong-tong.png`: sơ đồ luồng tổng, hai nhánh batch và streaming, kèm số ước lượng ở từng chặng.
- `docs/hinh/00-dung-luong-theo-nguon.png`: dữ liệu thô đang có theo nguồn. Đọc: mới có S5P (mẫu), FIRMS và Open-Meteo bằng 0.
- `docs/hinh/00-so-file-theo-ngay.png`: số file S5P theo ngày chụp. Đọc: mỗi ngày 1–2 quỹ đạo qua VN, khớp 1,43 quỹ đạo/ngày dùng để ước lượng.
- `docs/hinh/00-ti-le-dung-duoc-theo-ngay.png`: % điểm ảnh qa > 0,5. Đọc: đa số ngày 40–70%, tháng 7–8 có ngày rất thấp (15/08: 4%).
- `docs/hinh/00-uoc-luong-byte-moi-dong.png`: byte mỗi dòng theo định dạng. Đọc: CSV thô gấp ~3 lần các định dạng khác, các định dạng nén chênh nhau ít.
- `docs/hinh/00-uoc-luong-diem-anh-moi-o.png`: điểm ảnh mỗi ô theo độ phân giải lưới. Đọc: 0,05° chỉ 1 điểm/ô, 0,1° có 2, 0,25° có 8.

![Dung lượng theo nguồn](../hinh/00-dung-luong-theo-nguon.png)
![Số file theo ngày](../hinh/00-so-file-theo-ngay.png)
![Tỉ lệ dùng được](../hinh/00-ti-le-dung-duoc-theo-ngay.png)
![Byte mỗi dòng](../hinh/00-uoc-luong-byte-moi-dong.png)

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Dữ liệu có sẵn chỉ là mẫu ~180 MB | 23 file, 177,7 MB | đạt | `data_check` tổng 178 MB gồm cả script và báo cáo |
| FIRMS, Open-Meteo chưa tải | đúng, 0 file | đạt | |
| WSL còn Hadoop, Spark, Kafka | còn đủ, thêm cả Airflow và gói Spark–Kafka | đạt | thiếu thư viện đọc NetCDF / ghi Parquet trong WSL |
| Parquet nhỏ hơn CSV nhiều lần | ước tính pyarrow trên mẫu 14 ngày: 3,0–3,3 lần; CSV gzip còn nhỏ hơn Parquet (đo thật ở GĐ03 bằng Spark: Parquet zstd nhỏ hơn CSV 5,2 lần, CSV gzip lớn hơn Parquet) | đạt một phần | cột số thực khó nén; lý do chọn Parquet phải là đọc theo cột và phân vùng, không phải dung lượng |
| Lưới 0,1° hợp lý | 2,0 điểm ảnh/ô, 27% ô chỉ 1 điểm | đạt | xem QD-005 |

## (f) Bài học, việc tiếp

- Snappy (mặc định của Spark) gần như không nén được bảng này. Thí nghiệm định dạng ở GĐ03 cần đo cả zstd và gzip, và cần đo tốc độ truy vấn,
  vì chỉ nhìn dung lượng thì CSV gzip "thắng".
- Mỗi điểm ảnh S5P đã kèm gió ECMWF 10 m. Đây là phương án dự phòng tốt nếu Open-Meteo hết quota.
- Ổ F: còn 20,4 GB trong khi `ISO/` + `VirtualMachine/` chiếm ~19,7 GB. Nếu thiếu chỗ, chủ có thể cân nhắc chuyển hai thư mục này đi chỗ khác (không tự làm).
- Script đồ án cũ bật Kafka bằng Java 17 đặt riêng cho lệnh đó. Khi viết script bật ở GĐ01 cần kiểm tra Hadoop đang dùng Java nào (8 hay 17) và giữ tách biệt như cũ.
- Quyết định đã ghi: QD-001 đến QD-005 trong `docs/quyet-dinh/`.
- Việc tiếp: GĐ01 (xem `docs/STATUS.md`).
