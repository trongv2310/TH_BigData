# 03 · Lưu trữ HDFS và Parquet

Người làm: Nhóm 7 (phần việc của Đăng và Khải theo slide 5) · Bắt đầu: 2026-12-10 · Xong: 2026-12-10 · Kế hoạch: `docs/KE_HOACH.md` mục 6

## (a) Trước khi làm

**Chốt hướng gì.** Đưa dữ liệu thô lên vùng `raw/` của HDFS, rồi dùng Spark chuyển thành bảng Parquet theo cây thư mục slide 11:
`/co_vetinh/s5p_co/date=…` (bảng chính, giữ cột qa theo QD-004), `/co_vetinh/firms/year=…`, `/co_vetinh/weather/…`.
Vì đã cắt biến ở nguồn (QD-006), toàn bộ file .nc 2 năm chỉ ~0,45 GB, nên giữ **cả 24 tháng** trong `raw/` thay vì "vài tháng" như slide 11.
Sau đó chạy các thí nghiệm định dạng, kiểu nén, phân vùng, hệ số nhân bản để chọn cấu hình bằng số đo.

**Các phương án đã so.**

| Việc | Phương án | Chọn? | Vì sao |
|---|---|---|---|
| Chuyển NetCDF → bảng | A. Python 1 tiến trình (h5py + pyarrow) rồi `hdfs dfs -put` / B. Spark đọc file từ HDFS bằng `binaryFiles`, mỗi task mở file bằng h5py trong bộ nhớ | B; đo A trên 1 tháng làm đối chứng | B chạy song song và là xử lý phân tán thật |
| Định dạng | CSV / CSV gzip / Parquet snappy, gzip, zstd / ORC snappy, zstd | chọn theo số đo | đo thử pyarrow ở GĐ00: Parquet chỉ nhỏ hơn CSV ~3,3 lần, CSV gzip còn nhỏ hơn |
| Phân vùng | theo ngày (slide 11) / theo tháng / không phân vùng | giữ theo ngày nếu quét 2 năm < 30 s | |
| Hệ số nhân bản | 1 / 2 / 3 | 2 cho bảng sạch, 1 cho raw và thí nghiệm | 4 DataNode chung một ổ nên nhân bản chỉ minh hoạ cơ chế |

**Input → output dự kiến.**

| Input | Output | Bản ghi (ước lượng) |
|---|---|---|
| ~1.050 file .nc, ~0,45 GB | `s5p_co`, Parquet theo ngày, ~0,28 GB | ~9,1 triệu điểm ảnh có giá trị CO (12.480/ngày × 731) |
| 6 file FIRMS, 18,5 MB, 241.457 dòng (đã đo) | `firms`, Parquet theo năm, vài MB | 241.457 |
| 137 file JSON Open-Meteo, ~116 MB | `weather`, Parquet | 137 × 17.544 giờ ≈ 2,40 triệu |

**Kỳ vọng và vì sao.**

- Số dòng `s5p_co` trên HDFS khớp 100% với tổng điểm ảnh có giá trị đếm trong lúc đọc file.
- Chuyển đổi bằng Spark (B) nhanh hơn Python 1 tiến trình (A) ít nhất 2 lần trên cùng 1 tháng (ước lượng: 2 executor + nhiều file nhỏ đọc song song).
- Dung lượng so với CSV (căn cứ đo thử GĐ00): Parquet snappy ~0,33×, gzip ~0,29×, zstd ~0,30×, CSV gzip ~0,27×.
- Truy vấn chỉ cần 2 cột (CO trung bình theo tháng) trên Parquet nhanh hơn CSV gzip ít nhất 3 lần (đọc 2/10 cột, không phải đổi chữ ra số).
- Phân vùng theo ngày quét toàn bộ chậm hơn theo tháng 1,5–3 lần (nhiều file nhỏ) nhưng lọc 1 ngày nhanh nhất.
- Hệ số nhân bản 2 và 3 tốn đĩa gấp 2 và 3 lần, ghi chậm hơn; tắt 1 DataNode vẫn đọc được khi nhân bản ≥ 2.

**Sẽ đo gì, đo thế nào.** Thí nghiệm `chuyen_doi` (A/B: giây, số dòng); `dinh_dang` (mỗi phương án: `dung_luong` MB từ `hdfs dfs -du -s`,
`thoi_gian_ghi`, `thoi_gian_q1`, `q2`, `q3`, mỗi truy vấn 3 lần); `phan_vung` (`so_file`, `thoi_gian_quet_toan_bo`, `thoi_gian_loc_1_ngay`,
`thoi_gian_loc_1_thang`); `nhan_ban` (`dung_luong_that` theo DFS Used, `thoi_gian_ghi`, đọc được khi tắt 1 DataNode hay không).
Thí nghiệm định dạng chạy trên dữ liệu năm 2025 (thu nhỏ còn 1 năm để giữ đĩa); mỗi biến thể đo xong xoá ngay để ổ F: luôn còn ≥ 5 GB.

**Đạt khi.** `s5p_co` đủ mọi ngày có quỹ đạo, số dòng khớp; `firms`, `weather` đủ dòng; có số đo cho ≥ 5 định dạng × 3 truy vấn,
3 cách phân vùng, 3 mức nhân bản; ổ F: còn ≥ 5 GB.

## (b) Đã làm gì

| Thời điểm (10/12/2026) | Việc | Lệnh / cách làm | Kết quả |
|---|---|---|---|
| 19:34 | FIRMS lên HDFS rồi chuyển Parquet | `hdfs dfs -put` + `spark_nop.sh jobs/chuyen_firms_weather.py --nguon firms` | 241.457 dòng, khớp từng file nguồn |
| 19:36 | Thí nghiệm chuyển đổi 1 tháng (01/2024) | `jobs/chuyen_s5p_parquet.py` (B, YARN và local[4]) và `jobs/chuyen_s5p_python.py` (A) | lần đầu trên YARN lỗi `No module named 'pyarrow'`: container YARN không thấy thư viện cài kiểu `--user`, nên `spark_nop.sh` truyền `HOME`, `PYTHONPATH` cho executor |
| 19:58–20:03 | Năm 2024 lên HDFS và chuyển Parquet | `put` 8 tháng (180 s) + job B | 521 file → 4.055.479 dòng, 70,4 s |
| 20:03–20:08 | Thí nghiệm định dạng + nhân bản trên 2024 (lần 1) | `jobs/thi_nghiem_luu_tru.py --loai dinh_dang` và `--loai nhan_ban`, `--nam 2024` | **sai, đã bỏ số đo**: tham số `nam` trùng tên biến DataFrame nên Q3 lọc theo chuỗi vô nghĩa (0 dòng, 0,1 s) và nhãn số đo hỏng; đặt `dfs.replication` trong cấu hình Spark khi đang chạy không có tác dụng (r1 = r2 = r3) |
| 20:12–20:20 | Chạy lại sau khi sửa | đổi tên biến; nhân bản bằng `hdfs dfs -D dfs.replication=r -cp`; `infra/thu_tat_datanode.sh` | xem (c) |
| 20:20 | Chốt Parquet zstd, nhân bản 2 (QD-008) | `spark_nop.sh` thêm `spark.sql.parquet.compression.codec=zstd` | |
| 23:22–23:26 | Các tháng còn lại lên HDFS | `hdfs dfs -put` | `raw/s5p`: 1.045 file, 488 MB (210 s) |
| 23:26–23:29 | Chuyển `s5p_co` đủ 2 năm (B) | `spark_nop.sh jobs/chuyen_s5p_parquet.py --nen zstd` | 7.987.247 dòng, 729 ngày, 180,2 MB, 152,6 s |
| 23:29–23:33 | Đối chứng A trên đủ 2 năm | `python3 jobs/chuyen_s5p_python.py` (đọc .nc qua `/mnt/f`) | 7.987.247 dòng, 217,5 s |
| 23:33–23:35 | FIRMS (ghi lại bằng zstd), thời tiết; nhân bản 2 | `--nguon firms`, `--nguon weather --phan-vung thang`; `hdfs dfs -setrep -R -w 2` | thời tiết 2.403.528 dòng, 15,1 MB |
| 23:36–23:42 | CAMS; thí nghiệm phân vùng trên đủ 2 năm | `--nguon cams`; `thi_nghiem_luu_tru.py --loai phan_vung` | CAMS 736.848 dòng, 1,1 MB |

Thí nghiệm định dạng chạy trên năm 2024 thay vì 2025 như dự kiến ở (a): năm 2024 tải xong trước, cùng quy mô (~4 triệu dòng).

Đối chiếu số dòng: `s5p_co` trên HDFS có **7.987.247** dòng, đúng bằng số điểm ảnh có giá trị đếm độc lập bằng h5py trên Windows ở GĐ02 (lệch 0).
FIRMS 241.457 dòng bằng tổng 6 file CSV. Thời tiết 2.403.528 = 137 điểm × 17.544 giờ.

Cây thư mục HDFS sau giai đoạn (một bản / tính cả nhân bản):

```
/co_vetinh/raw          637,6 MB  (s5p .nc 488 MB, firms CSV, open_meteo JSON, ranh_gioi; nhân bản 1)
/co_vetinh/s5p_co       180,2 MB / 360,4 MB   date=YYYY-MM-DD, 729 thư mục
/co_vetinh/firms          3,0 MB /   6,0 MB   year=2024, year=2025
/co_vetinh/weather       15,1 MB /  30,1 MB   thang=YYYY-MM
/co_vetinh/cams_co        1,1 MB              thang=YYYY-MM
/co_vetinh/he_thong     322,1 MB              jar Spark (spark.yarn.archive)
DFS Used: 1,88 GB
```

## (c) Số đo

**Chuyển đổi NetCDF → Parquet (`chuyen_doi`)**

| Dữ liệu | A. Python 1 tiến trình | B. Spark local[4] | B. Spark YARN (2 executor) |
|---|---|---|---|
| 01/2024 (42 file, 375.547 dòng) | 14,5 s (xử lý 1,3 s + put 13 s) | 11,3 s | 18,0 s |
| 2024 (521 file, 4.055.479 dòng) | | | 70,4 s |
| 2 năm (1.045 file, 7.987.247 dòng) | 217,5 s (xử lý 34,5 s + put 729 thư mục 183 s) | | 152,6 s |

Chưa tính bước đưa .nc lên vùng `raw/` mà B cần (~415 s cho 24 tháng qua `/mnt/f`); vùng raw là yêu cầu của slide 11 nên không tính vào B.

**Định dạng (`dinh_dang`, năm 2024, 4.055.479 dòng, 8 file mỗi cách, trung bình 3 lần sau 1 lần chạy nóng)**

| Định dạng | MB | B/dòng | Ghi (s) | q1 (s) | q2 (s) | q3 (s) |
|---|---|---|---|---|---|---|
| CSV | 480,1 | 124 | 9,6 | 2,92 | 5,44 | 3,04 |
| CSV gzip | 126,5 | 33 | 16,2 | 3,36 | 5,91 | 3,52 |
| Parquet snappy | 110,7 | 29 | 4,0 | 0,15 | 0,57 | 0,25 |
| Parquet gzip | 90,6 | 23 | 4,9 | 0,15 | 0,57 | 0,25 |
| Parquet zstd | 92,1 | 24 | 3,3 | 0,11 | 0,55 | 0,17 |
| ORC snappy | 107,5 | 28 | 2,9 | 0,17 | 0,68 | 0,21 |
| ORC zstd | 90,8 | 23 | 3,5 | 0,21 | 0,64 | 0,26 |

**Tỉ lệ thực tế: Parquet zstd nhỏ hơn CSV 5,2 lần** (480,1 → 92,1 MB, tức 0,19×, cùng 4.055.479 dòng năm 2024, cả hai do Spark ghi).
Con số "~3,3 lần" (0,30×) trong kế hoạch chỉ là **ước tính** ở GĐ00 bằng pyarrow trên mẫu 14 ngày (174.716 dòng); số dùng trong báo cáo là 5,2 lần.
CSV gzip (126,5 MB) cũng lớn hơn Parquet zstd, ngược với đo thử GĐ00.

**Phân vùng (`phan_vung`, đủ 2 năm, 7.987.247 dòng)**

| Cách | Số file | MB | Ghi (s) | Quét toàn bộ (s) | Lọc 1 ngày (s) | Lọc 1 tháng (s) |
|---|---|---|---|---|---|---|
| theo ngày | 729 (+1 `_SUCCESS`) | 180,2 | 106,1 | 2,47 | 0,22 | 0,21 |
| theo tháng | 24 | 195,9 | 22,9 | 0,58 | 0,31 | 0,21 |
| không phân vùng, sắp theo ngày | 8 | 208,1 | 19,9 | 0,60 | 0,27 | 0,34 |

**Nhân bản (`nhan_ban`, bảng 2024 Parquet snappy 110,7 MB)**

| Hệ số | MB trên đĩa | Chép (s) | Tắt DataNode dn2 (đang giữ block của r1) |
|---|---|---|---|
| 1 | 110,7 | 3,7 | không đọc được (`Could not obtain block`) |
| 2 | 221,5 | 2,5 | vẫn đọc được |
| 3 | 332,2 | 2,8 | |

Thô → Parquet zstd: S5P 488 → 180,2 MB (2,7 lần); FIRMS 18,5 → 3,0 MB (6,2 lần); thời tiết 113,1 → 15,1 MB (7,5 lần); CAMS 17,6 → 1,1 MB (16 lần).
Ổ F: còn 6,96 GB; đĩa ảo WSL giữ nguyên 13,67 GB (HDFS dùng lại chỗ trống đã có bên trong).

## (d) Hình

![Thô và Parquet theo nguồn](../hinh/03-tho-va-parquet.png)
![Dung lượng 7 định dạng](../hinh/03-dinh-dang-dung-luong.png)
![Thời gian 3 truy vấn theo định dạng](../hinh/03-dinh-dang-truy-van.png)
![Thời gian ghi theo định dạng](../hinh/03-dinh-dang-thoi-gian-ghi.png)
![Phân vùng](../hinh/03-phan-vung.png)
![Nhân bản](../hinh/03-nhan-ban.png)
![Chuyển đổi A và B](../hinh/03-chuyen-doi-a-b.png)

- Thô và Parquet theo nguồn: mọi nguồn đều nhỏ đi sau khi chuyển; S5P giảm ít nhất (2,7 lần) vì vốn đã là NetCDF nén, CAMS giảm nhiều nhất (16 lần) vì JSON lặp tên trường.
- Dung lượng 7 định dạng: cột CSV cao gấp ~5 lần mọi cột còn lại; Parquet zstd 92,1 MB, nhỏ hơn CSV 5,2 lần và nhỏ hơn cả CSV gzip.
- Hình truy vấn: hai cụm cột CSV cao vượt hẳn, năm cụm Parquet/ORC sát đáy. Đó là lợi ích của lưu theo cột.
- Thời gian ghi: CSV gzip ghi chậm nhất (16,2 s), Parquet zstd 3,3 s, nhanh gần bằng ORC snappy; nén zstd không làm chậm khi ghi.
- Hình phân vùng: cột "quét toàn bộ" của phân vùng theo ngày cao gấp 4 lần hai cách còn lại, đó là cái giá của 729 file nhỏ.
- Nhân bản: dung lượng trên đĩa tăng đúng theo hệ số (110,7 / 221,5 / 332,2 MB); thời gian chép gần như không đổi.
- Chuyển đổi A và B: 1 tháng thì Python 1 tiến trình nhanh hơn Spark; 2 năm thì Spark YARN nhanh hơn 1,4 lần, phần thua của A chủ yếu là `hdfs put` 729 thư mục.

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Số dòng `s5p_co` khớp 100% số điểm ảnh đếm lúc đọc file | 7.987.247 = 7.987.247 | Đạt | |
| Spark (B) nhanh hơn Python 1 tiến trình (A) ít nhất 2 lần | 1 tháng: B chậm hơn (18,0 s so với 14,5 s); 2 năm: B nhanh hơn 1,4 lần | Đạt một phần | dữ liệu còn nhỏ, riêng phần xử lý của A chỉ 34,5 s; A thua vì `hdfs put` 729 thư mục nhỏ (183 s); B lợi dần khi dữ liệu lớn |
| Parquet zstd ~0,30× CSV, tức nhỏ hơn ~3,3 lần (ước tính GĐ00, pyarrow trên mẫu 14 ngày) | đo thật: 0,19×, **nhỏ hơn 5,2 lần** (480,1 → 92,1 MB) | Đạt | Spark ghi Parquet nén tốt hơn lần đo thử; CSV của Spark cũng dài hơn (124 so với ~100 B/dòng). Báo cáo dùng 5,2 lần |
| CSV gzip nhỏ hơn Parquet (đo thử pyarrow) | ngược lại: CSV gzip 126,5 MB, Parquet zstd 92,1 MB | Không | đo thử pyarrow trên mẫu 14 ngày không đại diện cho Spark; vì vậy phải đo thật |
| Truy vấn 2 cột (q2) trên Parquet nhanh hơn CSV gzip ≥ 3 lần | 10,7 lần (5,91 → 0,55 s) | Đạt | |
| Phân vùng theo ngày quét toàn bộ chậm hơn theo tháng 1,5–3 lần | 4,3 lần | Không | file nhỏ tốn hơn dự đoán (729 file, mỗi file ~0,25 MB) |
| Theo ngày lọc 1 ngày nhanh nhất | 0,22 s (theo tháng 0,31 s, không phân vùng 0,27 s) | Đạt | |
| Giữ theo ngày nếu quét 2 năm < 30 s | 2,47 s | Đạt | giữ `s5p_co` theo ngày như slide 11; bảng dẫn xuất (weather, cams, o_ngay) phân vùng theo tháng |
| Nhân bản 2/3 tốn đĩa gấp 2/3; tắt 1 DataNode vẫn đọc được khi ≥ 2 | 221,5 / 332,2 MB; r1 không đọc được, r2 đọc được | Đạt | |
| Ổ F: còn ≥ 5 GB | 6,96 GB | Đạt | |

## (f) Bài học, việc tiếp

- Hai lỗi trong chính script thí nghiệm làm số đo sai (trùng tên biến; đặt `dfs.replication` không có tác dụng). Phát hiện nhờ con số "đẹp bất thường"
  (0,1 s cho CSV 480 MB; ba mức nhân bản chiếm đĩa bằng nhau). Đã xoá số đo sai khỏi metrics và đo lại.
- Container YARN chạy Python không có `HOME` của người dùng nên không thấy thư viện cài `--user`: phải truyền qua `spark.executorEnv`.
- Với dữ liệu cỡ vài trăm MB, Spark không nhanh hơn Python nhiều; lợi thế thật là ghi thẳng lên HDFS song song và mở rộng được khi dữ liệu tăng.
- Phân vùng quá nhỏ (0,25 MB/file) có giá rõ ràng; giữ theo ngày cho `s5p_co` vì đề xuất và vì vẫn nhanh, còn bảng mới dùng theo tháng.
- Việc tiếp: GĐ04.
