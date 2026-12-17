# Kế hoạch thực hiện đồ án: giám sát CO trên Việt Nam từ dữ liệu vệ tinh

Lập ngày 10/12/2026. Kế hoạch bám theo đề xuất đã trình thầy (`SlideDeXuat/Slide_DeXuat_DoAn_BigData_CO_VeTinh.pptx`).
Chỗ nào lệch đề xuất đều có lý do và có file riêng trong `docs/quyet-dinh/`.

Quy ước đọc số trong file này:

- **Đã đo**: số lấy từ máy, có trong `metrics/so_do.jsonl` hoặc `data_check/report_*.md`.
- **Ước lượng**: suy ra từ số đã đo, có ghi cách tính. Khi làm thật sẽ đo lại và ghi vào nhật ký giai đoạn tương ứng.
- Viết số kiểu Việt Nam: `1.050` là một nghìn không trăm năm mươi, `0,28` là không phẩy hai tám.

## 1. Luồng tổng

![Sơ đồ luồng tổng](hinh/luong-tong.png)

Cùng sơ đồ đó dạng mermaid (xem được trên VS Code có extension Markdown Preview Mermaid, hoặc GitHub):

```mermaid
flowchart LR
  subgraph NGUON[Nguồn]
    OFFL[S5P CO lịch sử<br/>NetCDF, 2024-2025]
    FIRMS[NASA FIRMS<br/>CSV điểm cháy]
    METEO[Open-Meteo<br/>JSON thời tiết]
    NRT[S5P NRT + FIRMS NRT<br/>gần thực]
  end
  OFFL --> TAI[GĐ02 Thu thập<br/>Harmony cắt khung VN]
  FIRMS --> TAI
  METEO --> TAI
  TAI --> HDFS[(GĐ03 HDFS<br/>raw + Parquet theo ngày)]
  HDFS --> SPARK[GĐ04-05 Spark on YARN<br/>lọc qa, gộp lưới 0,1°, ghép nguồn<br/>SQL, K-Means, hồi quy]
  SPARK --> KQ[Kết quả batch<br/>HDFS /output]
  NRT --> PROD[GĐ06 Producer] --> KAFKA[[Kafka]] --> SSS[Spark Structured Streaming]
  SPARK -. ngưỡng P95 .-> SSS
  SSS --> CB[Cảnh báo]
  KQ --> DASH[GĐ07 Dashboard]
  CB --> DASH
  SO[metrics/so_do.jsonl] --> DASH
```

Hệ thống có hai nhánh như slide 9. Nhánh batch xử lý 2 năm lịch sử để tìm quy luật (CO theo vùng, theo mùa, liên hệ với cháy)
và tính ngưỡng "CO cao bất thường" cho từng ô lưới. Nhánh streaming nhận file vệ tinh mới mỗi ngày, so với ngưỡng đó và phát cảnh báo.

## 2. Các giai đoạn trong một bảng

Người phụ trách lấy theo bảng phân công ở slide 5.

| GĐ | Việc | Slide | Phụ trách | Input chính | Output chính (ước lượng) | Tiêu chí môn |
|---|---|---|---|---|---|---|
| 00 | Khảo sát, kiểm kê, lập kế hoạch | 4, 8 | cả nhóm | file mẫu, báo cáo 30/11 | kế hoạch này, số đo đầu tiên | 5 |
| 01 | Dựng môi trường HDFS, YARN, Spark, Kafka | 9, 11 | Đăng | phần mềm có sẵn trong WSL | cụm chạy được, bảng RAM từng dịch vụ | 2 |
| 02 | Thu thập 3 nguồn, 01/2024–12/2025 | 10 | Khải | 1.050 quỹ đạo S5P, 6 file FIRMS, API Open-Meteo | ~4,9 GB .nc đã cắt, ~30 MB CSV, ~0,1–0,2 GB JSON | 1 |
| 03 | NetCDF → Parquet trên HDFS, thí nghiệm định dạng | 11 | Đăng, Khải | file .nc, CSV, JSON | bảng `s5p_co` ~9,1 triệu dòng, ~0,28 GB | 2 |
| 04 | Spark batch: lọc qa, gộp lưới, ghép nguồn | 12 | Trọng | `s5p_co`, `firms`, `weather` | bảng ô–ngày ~3,7 triệu dòng | 2, 3 |
| 05 | Phân tích và học máy | 12 | Trọng | bảng ô–ngày | tương quan, cụm, mô hình hồi quy, ngưỡng P95 | 3 |
| 06 | Streaming gần thực và cảnh báo | 13 | Sang | file NRT, FIRMS NRT | topic Kafka, cảnh báo trên HDFS | 2, 3 |
| 07 | Trực quan và dashboard | 14 | Sang | `/output`, cảnh báo, `metrics/` | hình cho báo cáo, app dashboard | 4 |
| 08 | Báo cáo Word, PPT, demo | 17 | cả nhóm | nhật ký, hình, số đo | file nộp | 5, 6 |

Tiêu chí môn (đánh số theo QD môn học): 1 tính ứng dụng (1 điểm), 2 lưu trữ và xử lý phân tán (2), 3 mô hình xử lý (2,5),
4 trực quan hoá (2,5), 5 trình bày báo cáo (1), 6 phân công nhóm (1). Đối chiếu chi tiết ở mục 12.

## 3. Căn cứ số liệu

Mọi ước lượng trong kế hoạch đều tính từ các số dưới đây. Đổi số nào ở đây thì các ước lượng phía sau đổi theo.

| Số liệu | Giá trị | Loại | Nguồn |
|---|---|---|---|
| Số quỹ đạo S5P OFFL đi qua khung VN | 521 (2024), 529 (2025), tổng 1.050 | đã đo | `data_check/report_20261130.md` (CMR) |
| Dung lượng file S5P nguyên (toàn cầu) | ~228 MB/file | đã đo | như trên |
| Dung lượng file đã cắt khung VN qua Harmony | 4,73 MB/file (20 file mẫu, 94,6 MB) | đã đo | `metrics` gd 00, `kiem_ke_du_lieu` |
| Số quỹ đạo mỗi ngày | 1,43 (20 file / 14 ngày) | đã đo | như trên |
| Điểm ảnh trong khung VN có giá trị CO | 12.480 dòng/ngày (TB 14 ngày mẫu 2025) | đã đo | `metrics` gd 00, `uoc_luong_kich_thuoc` |
| Điểm ảnh dùng được (qa > 0,5) | 10.446 dòng/ngày; theo ngày từ 4% đến 68% (OFFL), 53–72% (2 ngày NRT) | đã đo | `metrics` gd 00, `kiem_ke_du_lieu` |
| Byte mỗi dòng (9 cột) | CSV 101,6; CSV gzip 27,0; Parquet snappy 33,7; gzip 29,5; zstd 30,4 | đã đo (pyarrow) | `metrics` gd 00, `uoc_luong_kich_thuoc` |
| Ô lưới 0,1° có dữ liệu mỗi ngày | 5.129 ô, 2,0 điểm ảnh/ô | đã đo | `metrics` gd 00, `uoc_luong_luoi` |
| Điểm cháy FIRMS tại VN | ~138,7 nghìn (2024), ~102,8 nghìn (2025), 3 nguồn cộng lại | ước lượng từ 100 KB đầu file | `data_check/report_20261130.md` |
| File NRT qua VN | 8 file / 3 ngày, trễ 0,9 giờ, 22 MB/file | đã đo | `data_check/report_20261130.md` |
| Số ngày 01/2024–12/2025 | 731 (2024 nhuận) | | |

Suy ra cho 2 năm (ước lượng):

- Bảng `s5p_co`: 12.480 × 731 ≈ **9,1 triệu dòng** có giá trị CO, trong đó ≈ 7,6 triệu dòng qa > 0,5.
- Dung lượng: Parquet zstd 30,4 B × 9,1 triệu ≈ **0,28 GB**; CSV ≈ 0,93 GB; CSV gzip ≈ 0,25 GB.
- File .nc đã cắt: 4,73 MB × 1.050 ≈ **4,9 GB**. Nếu tải nguyên file: 228 MB × 1.050 ≈ 240 GB.
- Bảng ô–ngày lưới 0,1°: 5.129 × 731 ≈ **3,7 triệu dòng**.

Hình kèm: [dung lượng theo nguồn](hinh/00-dung-luong-theo-nguon.png), [byte mỗi dòng theo định dạng](hinh/00-uoc-luong-byte-moi-dong.png),
[điểm ảnh mỗi ô theo độ phân giải](hinh/00-uoc-luong-diem-anh-moi-o.png), [tỉ lệ dùng được theo ngày](hinh/00-ti-le-dung-duoc-theo-ngay.png).

Một phát hiện từ phép đo thử nên biết sớm (ước tính bằng pyarrow trên mẫu 14 ngày; GĐ03 đo thật bằng Spark: Parquet zstd nhỏ hơn CSV **5,2 lần**,
CSV gzip lớn hơn Parquet zstd, xem nhật ký 03): Parquet nhỏ hơn CSV thô khoảng 3,3 lần, nhưng **CSV nén gzip còn nhỏ hơn Parquet một chút**
(27,0 so với 30,4 B/dòng), vì cột số thực (lat, lon, CO) gần như ngẫu nhiên nên khó nén. Nén snappy gần như không có tác dụng (33,7 so với 33,8 B/dòng
không nén). Vì vậy lý do chọn Parquet trong báo cáo không nên là "nhỏ hơn", mà là đọc theo cột, bỏ qua được partition và chia nhỏ được cho nhiều task
(mục 6 sẽ đo).

## 4. GĐ01: Môi trường

**Mục tiêu.** Cụm HDFS + YARN + Spark chạy được job đọc/ghi HDFS, Kafka sẵn sàng; biết mỗi dịch vụ ăn bao nhiêu RAM để không chạy quá sức máy.

**Input → output.**

- Input: phần mềm đã có trong WSL Ubuntu 22.04 (kiểm tra 10/12/2026): Hadoop 3.3.6 có script bật 4 DataNode, PySpark 3.5.1 (pip),
  gói `spark-sql-kafka-0-10_2.12-3.5.1` đã có trong `~/.ivy2`, Kafka 4.1.2 (KRaft), Airflow 3.3.2, Java 8 và 17.
  Còn thiếu thư viện Python trong WSL: `h5py`, `pyarrow`, `pandas` (cần để đọc NetCDF và ghi Parquet), ước lượng ~0,2 GB.
- Output: `pipeline/infra/` gồm script bật/tắt theo thứ tự và kiểm tra sức khoẻ; cấu hình YARN cho Spark; bảng RAM, thời gian khởi động.

**Phương án.**

| Tiêu chí | A. WSL Ubuntu có sẵn (chọn) | B. Docker Compose | C. Hadoop chạy thẳng trên Windows |
|---|---|---|---|
| Đã có sẵn | Hadoop, Spark, Kafka, Airflow đều có | Docker Desktop có, image Hadoop/Kafka chưa có | Hadoop 3.3.6 + winutils có |
| Phải tải thêm | ~0,2 GB thư viện Python | vài GB image (ước lượng) | Spark, Kafka; Airflow không chạy trên Windows |
| RAM phụ trội | máy ảo WSL | máy ảo WSL của Docker + mỗi container | thấp nhất |
| Giống bài thực hành tuần 2 (Ubuntu, pseudo-distributed) | giống | khác (container) | khác |
| Nhóm dựng lại trên máy khác | phải cài tay theo hướng dẫn | dễ nhất (1 file compose) | khó |
| Rủi ro | phải bật đúng thứ tự, Java 8/17 tách riêng | thêm một lớp phải gỡ lỗi | Spark/Kafka trên Windows hay lỗi đường dẫn, quyền |

Chọn A vì đã dùng chạy được ở đồ án môn trước, không phải tải gì lớn (theo quy ước "dùng cái đã có"), và giống bài thực hành.
B để dành nếu thành viên khác cần dựng trên máy họ. Chi tiết: `docs/quyet-dinh/QD-001-moi-truong-wsl.md`.

Cấu hình YARN ban đầu theo bài thực hành tuần 2: NodeManager 4096 MB, 2 vcore (hiện `yarn-site.xml` trong WSL chưa đặt hai giá trị này).
Nâng lên 4 vcore để chạy được thí nghiệm nhiều executor nếu đo RAM thấy còn chỗ.

**Kỳ vọng (ước lượng).** Bật HDFS + YARN dưới 2 phút (script cũ chờ safe mode tối đa 180 giây). SparkPi trên YARN từ lúc submit đến lúc xong dưới 60 giây.
Đặt `spark.yarn.archive` (đưa sẵn jar Spark lên HDFS) rút ngắn thời gian submit vì Spark không phải nén và tải toàn bộ thư mục `jars` mỗi lần.

**Chỉ số và cách đo.**

| Chỉ số | Cách đo |
|---|---|
| thời gian bật từng dịch vụ (s) | script bật ghi giờ trước/sau, gọi `ghi_so_do.py` |
| RAM từng tiến trình (MB) | `ps -o rss,cmd` cho NameNode, 4 DataNode, RM, NM, Kafka, driver, executor |
| dung lượng HDFS, số DataNode sống | `hdfs dfsadmin -report` |
| thời gian SparkPi local[4] và YARN | đo ngoài bằng `bam_gio` |
| thời gian submit có/không `spark.yarn.archive` | chạy mỗi cách 3 lần |

**Thí nghiệm.** (1) local[4] so với YARN cho cùng một job nhỏ, để thấy chi phí khởi động YARN. (2) Có và không có `spark.yarn.archive`.

**Đạt khi.** 4 DataNode sống; YARN cấp được ít nhất 2 executor; Spark đọc/ghi được `hdfs:///co_vetinh/`; tổng RAM khi HDFS + YARN + 1 job Spark
cùng chạy thấp hơn RAM cấp cho WSL ít nhất 1 GB.

**Rủi ro.**

- RAM: lúc kiểm tra, Windows chỉ còn trống 1,3–1,9 GB (máy đang mở nhiều ứng dụng), WSL nhận tối đa ~7,6 GB.
  Không bật Airflow cùng lúc với Kafka + Spark streaming; đóng ứng dụng nặng khi chạy; cân nhắc tạo `.wslconfig` (để chủ quyết, mục 14).
- File đĩa ảo WSL `ext4.vhdx` nằm trên F:, lớn dần và không tự co khi xoá dữ liệu. Theo dõi kích thước sau mỗi giai đoạn.
- HDFS đang chứa dữ liệu đồ án môn trước (thư mục `/co`, `/live`...). Đồ án này chỉ dùng `/co_vetinh/`, không xoá thư mục cũ.
- Đừng bật cùng lúc Hadoop bản Windows (`F:\HK1_Nam04\BigData\hadoop-3.3.6`) và Hadoop trong WSL: trùng cổng 9870, 8088, 9000.

## 5. GĐ02: Thu thập

**Mục tiêu.** Tải đủ dữ liệu 01/2024–12/2025 của 3 nguồn về vùng tạm `data/raw/` trên F:, có danh sách theo dõi từng file để tải tiếp được khi lỗi.

**Input → output (ước lượng).**

| Nguồn | Input | Output | Số bản ghi |
|---|---|---|---|
| S5P CO OFFL | 1.050 quỹ đạo trong CMR (`C2087132178-GES_DISC`) | ~1.050 file .nc đã cắt, ~4,9 GB, `data/raw/s5p/YYYY-MM/` | ~9,1 triệu điểm ảnh có giá trị |
| FIRMS | 6 file CSV năm (VIIRS S-NPP, VIIRS NOAA-20, MODIS × 2024, 2025) | `data/raw/firms/`, ~30 MB (ước lượng ~120 B/dòng) | ~241 nghìn điểm cháy |
| Open-Meteo thời tiết | API lịch sử, theo điểm lưới trên đất liền VN | `data/raw/open_meteo/`, ~0,1–0,2 GB JSON | ~2,3 triệu dòng giờ (lưới 0,5°) |
| Open-Meteo CO mô hình (CAMS) | API chất lượng không khí | như trên | cần kiểm tra API có lịch sử 2024 không |

Số điểm lưới thời tiết ước lượng theo diện tích đất liền VN (~331 nghìn km²): ~450 điểm nếu lưới 0,25°, ~110–130 điểm nếu lưới 0,5°.
Lưới 0,5°: 130 điểm × 17.544 giờ ≈ 2,3 triệu dòng.

**Phương án tải S5P.**

| Tiêu chí | A. Harmony cắt khung VN (chọn) | B. Tải nguyên file rồi tự cắt | C. OPeNDAP |
|---|---|---|---|
| Dung lượng tải | ~4,9 GB (đã đo 4,73 MB/file) | ~240 GB | nhỏ, chỉ biến cần |
| Chỗ đĩa cần | ~4,9 GB, hoặc 1 tháng ~0,2 GB nếu xoá dần | ≥ 228 MB mỗi lần, nhưng tải rất lâu | nhỏ |
| Độ ổn định | hay báo 403 EULA giả, phải thử lại (đã gặp 30/11) | ổn định | chậm, khó cắt theo dải quét |
| Đã thử | rồi (20 file mẫu) | chưa | chưa |

Chọn A. Thí nghiệm đối chứng nhỏ: lấy 3 quỹ đạo, tải bằng A và B, so MB và thời gian. Kỳ vọng A giảm dung lượng tải ≥ 95% (4,73/228 ≈ 2%).
Gửi Harmony theo lô (một job nhiều quỹ đạo, ví dụ 1 tuần) so với từng quỹ đạo: đo thông lượng quỹ đạo/giờ trên 1 tháng trước rồi mới chạy hết.
Chưa có số đo thời gian Harmony nên chưa ước lượng tổng thời gian tải; nếu ~60 giây/quỹ đạo chạy tuần tự thì ~17,5 giờ (con số giả định, sẽ thay bằng số đo).

**Phương án lưới thời tiết.** 0,25° (~450 điểm, gần độ phân giải gốc ERA5) hay 0,5° (~130 điểm) hay chỉ 3 vùng trọng tâm (~20 điểm).
Bản miễn phí của Open-Meteo giới hạn 10.000 lượt gọi/ngày và một yêu cầu nhiều biến hoặc nhiều ngày bị tính thành nhiều lượt.
Cách làm: gọi thử 1 điểm × 2 năm, đọc số lượt bị tính, rồi chọn lưới dày nhất mà tải xong trong 2 ngày. Mặc định nghiêng về 0,5°.
Dự phòng có sẵn: mỗi điểm ảnh S5P đã kèm gió ECMWF ở độ cao 10 m (`eastward_wind`, `northward_wind`, kiểm tra 10/12/2026), nên dù Open-Meteo
thiếu vẫn có gió đúng giờ vệ tinh bay qua.

**Chỉ số.** Số quỹ đạo CMR trả về và số tải được (độ đủ, %); MB tải; giây mỗi quỹ đạo; số lần thử lại; số dòng FIRMS theo nguồn/năm;
số điểm và số lượt gọi Open-Meteo, số lỗi 429. Tất cả ghi vào `metrics/so_do.jsonl`, giai đoạn 02.

**Đạt khi.** Tải được ≥ 98% quỹ đạo trong danh sách CMR (phần thiếu ghi rõ lý do); đủ 6 file FIRMS; Open-Meteo đủ mọi điểm × 731 ngày.

**Rủi ro.** Token Earthdata có hạn dùng (thường 60 ngày), hết hạn thì Harmony báo 401; quota Open-Meteo; mạng chậm;
ổ F: còn 20,4 GB nên tải xong tháng nào chuyển Parquet tháng đó (GĐ03) rồi mới tải tiếp nếu thiếu chỗ.

**Nên làm sớm.** Bật một producer đơn giản tải file NRT mới về `data/raw/s5p_nrt/` ngay từ GĐ02, để khi tới GĐ06 đã có vài tuần dữ liệu gần thực thật để chạy và phát lại.

## 6. GĐ03: Lưu trữ HDFS và Parquet

**Mục tiêu.** Đưa dữ liệu lên HDFS theo cây thư mục ở slide 11; chuyển NetCDF thành bảng `s5p_co` dạng Parquet phân vùng theo ngày;
đo để chọn định dạng, kiểu nén, cách phân vùng, hệ số nhân bản bằng số thật.

Cây thư mục HDFS (giữ như slide 11):

```
/co_vetinh/
├─ raw/s5p/YYYY-MM/*.nc       giữ vài tháng làm minh chứng vùng raw
├─ s5p_co/date=YYYY-MM-DD/    Parquet, bảng chính
├─ firms/year=YYYY/
├─ weather/date=YYYY-MM-DD/
├─ stream/s5p_nrt/  stream/canh_bao/
├─ output/                   bảng tổng hợp, mô hình, ngưỡng
└─ thi_nghiem/               bản sao cho thí nghiệm định dạng, xoá sau khi đo
```

Lược đồ `s5p_co` (mỗi dòng một điểm ảnh trong khung VN có giá trị CO):

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| thoi_gian_utc | timestamp | giờ quét dòng ảnh |
| quy_dao | int | số quỹ đạo |
| lat, lon | float | tâm điểm ảnh |
| co | float | cột CO, mol/m² (`carbonmonoxide_total_column`) |
| co_sai_so | float | độ chính xác của `co`, mol/m² |
| qa | float | chất lượng 0–1; NASA khuyên bỏ qa < 0,5 |
| gio_u, gio_v | float | gió ECMWF 10 m, m/s |
| date | (thư mục) | ngày, dùng để phân vùng |

Bảng giữ cả điểm qa thấp; lọc qa > 0,5 làm trong Spark ở GĐ04. Đây là chỗ lệch nhẹ so với slide 10 (slide lọc ngay lúc tiền xử lý),
lý do ở `docs/quyet-dinh/QD-004-giu-qa-loc-trong-spark.md`. Có nên giữ thêm cột `carbonmonoxide_total_column_corrected` (bản đã khử sọc) không
sẽ quyết ở GĐ02 sau khi so hai cột trên dữ liệu mẫu.

**Phương án chuyển NetCDF → Parquet.**

| | A. Python 1 tiến trình | B. Spark job (chọn) |
|---|---|---|
| Cách chạy | h5py + pyarrow đọc từng file, ghi Parquet cục bộ, rồi `hdfs dfs -put` | file .nc lên `raw/` trên HDFS; mỗi task Spark lấy một nhóm file, đọc bằng h5py, trả về dòng; Spark ghi Parquet thẳng lên HDFS |
| Song song | không | nhiều task cùng lúc |
| Thể hiện xử lý phân tán | không | có |
| Độ phức tạp | thấp | vừa (task phải chép file từ HDFS ra thư mục tạm trước khi h5py mở) |

Chọn B; chạy A trên cùng 1 tháng làm đối chứng. Kỳ vọng B nhanh hơn A ít nhất 2 lần với 4 task song song (ước lượng, giới hạn bởi tốc độ đọc đĩa).

**Thí nghiệm định dạng và nén.** Dữ liệu năm 2025 (~4,6 triệu dòng), Spark ghi vào `/co_vetinh/thi_nghiem/` với replication 1.

| Phương án | Kỳ vọng dung lượng so với CSV (căn cứ: đo thử pyarrow) |
|---|---|
| CSV | 1× |
| CSV gzip | ~0,27× |
| Parquet snappy (mặc định của Spark 3.5) | ~0,33× |
| Parquet gzip | ~0,29× |
| Parquet zstd | ~0,30× (GĐ03 đo thật: 0,19×, nhỏ hơn 5,2 lần) |
| ORC snappy, ORC zstd | chưa đo thử (pyarrow trên Windows không ghi ORC); đo luôn trong Spark |

Mỗi phương án đo: dung lượng trên HDFS (`hdfs dfs -du -s`), thời gian ghi, và 3 truy vấn, mỗi truy vấn chạy 3 lần:
Q1 đếm dòng và CO trung bình toàn bảng; Q2 CO trung bình theo tháng (chỉ cần 2 cột); Q3 lọc tháng 3 vùng Tây Bắc.
Kỳ vọng: Q2 trên Parquet nhanh hơn CSV gzip ít nhất 3 lần (chỉ đọc 2 trên 9 cột, không phải đọc chữ ra số; ước lượng).
Chọn zstd nếu ghi chậm hơn snappy không quá 20%, nếu không thì giữ snappy.

**Thí nghiệm phân vùng.**

| | Theo ngày (đề xuất) | Theo tháng | Không phân vùng, sắp theo ngày |
|---|---|---|---|
| Số thư mục 2 năm | 731 | 24 | 1 |
| Cỡ file Parquet | ~0,37 MB | ~11 MB | ~0,28 GB tổng |
| Kỳ vọng | truy vấn 1 ngày nhanh nhất | quét toàn bộ nhanh hơn | dựa vào thống kê min/max trong file |

Ước lượng quét toàn bộ với phân vùng theo ngày chậm hơn theo tháng 1,5–3 lần vì nhiều file nhỏ (Spark tính thêm chi phí mở mỗi file).
Giữ theo ngày như đề xuất nếu quét toàn bộ 2 năm vẫn dưới 30 giây; nếu không, đổi sang theo tháng và ghi quyết định mới.

**Thí nghiệm hệ số nhân bản (replication).** 1, 2, 3 trên cùng bảng: đo dung lượng thật (`DFS Used`), thời gian ghi.
Thử tắt 1 DataNode khi replication 2: vẫn đọc được, `hdfs fsck` báo thiếu bản sao rồi tự chép bù. Lưu ý trong báo cáo: 4 DataNode nằm chung một ổ
nên nhân bản ở đây chỉ để minh hoạ cơ chế, không tăng an toàn thật. Dự kiến: replication 2 cho bảng sạch và kết quả, 1 cho raw (tải lại được) và thí nghiệm.

**Output (ước lượng).** `s5p_co` ~9,1 triệu dòng, ~0,28 GB, ×2 bản sao ≈ 0,56 GB đĩa; `firms` ~241 nghìn dòng, vài MB; `weather` ~2,3 triệu dòng, vài chục MB;
`raw/s5p` 3 tháng ≈ 0,6 GB.

**Đạt khi.** Số dòng trên HDFS bằng đúng số điểm ảnh đếm được lúc đọc file (lệch 0); ngày nào có quỹ đạo thì có partition;
có đủ số đo cho ít nhất 5 định dạng × 3 truy vấn.

**Rủi ro.** File nhỏ (731 file ~0,37 MB, nhỏ hơn nhiều so với block 128 MB); `ext4.vhdx` phình; Spark ghi CSV 2025 tốn thêm ~0,47 GB tạm thời.

## 7. GĐ04: Xử lý batch bằng Spark

**Mục tiêu.** Từ `s5p_co`, `firms`, `weather` tạo bảng ô–ngày (mỗi dòng một ô lưới trong một ngày) để phân tích, đúng ý slide 15:
"gộp về chung lưới ô và khung giờ rồi mới ghép". Đo hiệu năng Spark khi đổi cấu hình.

**Các bước.**

1. Lọc qa > 0,5 (chạy thêm qa > 0,7 để xem số liệu nhạy thế nào với ngưỡng).
2. Gán ô: `o_lat = floor((lat - 8,2) / 0,1)`, `o_lon = floor((lon - 102,1) / 0,1)`.
3. CO theo ô–ngày: trung bình, trung vị, độ lệch chuẩn, số điểm ảnh.
4. FIRMS theo ô–ngày (ngày giờ VN): số điểm cháy, tổng FRP; thêm số điểm cháy trong 3×3 ô xung quanh (~33 km).
5. Thời tiết: mỗi ô 0,1° lấy điểm thời tiết gần nhất, giá trị lúc 13:00–14:00 giờ VN (vệ tinh bay qua ~13:30) và tổng mưa trong ngày.
6. Spark SQL: CO theo vùng (Tây Bắc, ĐBSCL, Hà Nội, TP.HCM), tháng, mùa; độ phủ (số ô có dữ liệu mỗi ngày); tỉ lệ điểm bị loại theo tháng.

**Phương án độ phân giải lưới (đã đo thử trên 14 ngày mẫu).**

| Lưới | Ô trong khung | Ô có dữ liệu/ngày | Điểm ảnh/ô | Ô chỉ có 1 điểm | Ô–ngày 2 năm |
|---|---|---|---|---|---|
| 0,05° (~5,5 km) | 44.992 | 10.326 | 1,0 | 99% | ~7,5 triệu |
| **0,1° (~11 km, chọn)** | 11.248 | 5.129 | 2,0 | 27% | ~3,7 triệu |
| 0,25° (~28 km) | 1.830 | 1.219 | 8,0 | 9% | ~0,9 triệu |

0,05° nhỏ ngang một điểm ảnh (5,5 × 7 km) nên gần như không gộp được gì. 0,25° gộp tốt nhưng một ô rộng ~28 km làm nhoè các đám cháy.
0,1° là điểm cân bằng, đúng như hướng đã chốt lúc khảo sát. Chạy lại phép đo trên toàn bộ 2 năm bằng Spark để xác nhận.
Chi tiết: `docs/quyet-dinh/QD-005-luoi-0-1-do.md`.

**Thí nghiệm hiệu năng.**

- E1, số partition shuffle: `spark.sql.shuffle.partitions` = 200 (mặc định), 48, 12, mỗi mức chạy khi bật và khi tắt AQE.
  Spark 3.5 bật AQE mặc định, tự gộp partition shuffle nhỏ, nên khi bật AQE ba mức có thể chênh ít; khi tắt AQE kỳ vọng 12–48 nhanh hơn 200 khoảng 20–50%
  vì dữ liệu chỉ ~0,3 GB mà 200 task nhỏ tốn chi phí lập lịch (ước lượng).
- E2, số executor trên YARN: 1, 2, 3 executor (mỗi cái 1 core, 1 GB), so thêm với local[4].
  Mỗi executor 1 GB thực chiếm ~1,4 GB trong YARN (cộng phần overhead tối thiểu 384 MB), cộng ApplicationMaster, nên mức 3 executor cần NodeManager ~5–6 GB, 4 vcore;
  chỉ chạy mức này nếu số đo RAM ở GĐ01 cho phép.
  Kỳ vọng tăng executor thì nhanh lên nhưng không tỉ lệ thuận, vì cùng một máy và một ổ đĩa (ước lượng 2 executor nhanh hơn 1 khoảng 1,5 lần).

**Kỳ vọng tổng (ước lượng).** Job tạo bảng ô–ngày cho 2 năm chạy dưới 5 phút trên YARN, kể cả thời gian khởi động.
Căn cứ: đầu vào chỉ ~9 triệu dòng, ~0,3 GB Parquet; các phép tính là lọc, gán ô, group by. Chưa có số đo Spark trên máy này.

**Chỉ số.** Thời gian job (s); số task; shuffle read/write (MB) lấy từ Spark REST API (`http://localhost:4040/api/v1/...`) trước khi job kết thúc
hoặc từ event log; số dòng vào và ra; tỉ lệ điểm bị loại theo tháng; số ô có dữ liệu mỗi ngày.

**Đạt khi.** Bảng ô–ngày có đủ 731 ngày (ngày không có điểm nào dùng được ghi rõ); tổng số điểm ảnh sau khi gộp bằng số điểm sau lọc;
bảng tổng hợp theo vùng–tháng có trong `/co_vetinh/output/` và vẽ được.

**Mở rộng (slide 9 ghi "dự kiến").** Airflow điều phối GĐ02 → GĐ04 cho một tháng mới. So với một script bash chạy tuần tự:
Airflow có lịch chạy, tự thử lại, xem được trên giao diện, nhưng tốn thêm RAM. Chỉ bật khi demo.

## 8. GĐ05: Phân tích và học máy

**Mục tiêu.** Trả lời 3 câu hỏi ở slide 3 bằng số: CO thay đổi theo vùng và mùa ra sao; điểm cháy liên hệ thế nào với CO tăng;
ngưỡng nào thì gọi là CO cao bất thường (dùng cho cảnh báo ở GĐ06). Đề xuất không có phần dự báo CO tương lai, nên không làm.

**5a. Tương quan CO và điểm cháy (Spark SQL, `corr`).** Tương quan Pearson và Spearman giữa CO ô–ngày (và độ lệch so với trung bình cùng ô cùng tháng)
với số điểm cháy trong ô và trong 3×3 ô, trễ 0, 1, 2 ngày; tách theo mùa khô/mưa và theo vùng. So thêm CO trung bình của ô có cháy với ô không cháy cùng ngày.
Giả thuyết (chưa có số): tương quan dương, rõ nhất ở Tây Bắc tháng 2–4, trễ 0–1 ngày.

**5b. Phân cụm.** Mỗi ô một vector: 12 giá trị CO trung bình theo tháng (đã chuẩn hoá) và mật độ điểm cháy trong năm; không đưa toạ độ vào để cụm phản ánh
"hành vi" chứ không phải vị trí. So K-Means với Bisecting K-Means (đều có trong MLlib), k từ 2 đến 8, chọn theo silhouette.
Output: bản đồ cụm, bảng silhouette theo k, thời gian huấn luyện. Số dòng: tối đa 11.248 ô.

**5c. Hồi quy ước lượng CO ô–ngày.** Đặc trưng: điểm cháy (ô, 3×3 ô, trễ 1–2 ngày), tổng FRP, gió u/v, mưa, nhiệt độ, sin/cos của tháng, vĩ độ, kinh độ.
Huấn luyện trên 2024 (~1,9 triệu dòng), kiểm tra trên 2025 (~1,9 triệu dòng), chia theo thời gian để mô hình không "nhìn trước" tương lai.

| Mô hình | Vai trò |
|---|---|
| Trung bình cùng ô cùng tháng năm 2024 | mốc so sánh (baseline) |
| Linear Regression | mô hình đơn giản nhất |
| Random Forest | đối chứng |
| GBT (Gradient-Boosted Trees) | dự kiến tốt nhất |

Chỉ số: RMSE, MAE, R² trên 2025; thời gian huấn luyện; độ quan trọng của đặc trưng. Đạt khi mô hình tốt nhất có RMSE thấp hơn baseline.
Không đạt thì ghi đúng kết quả và phân tích vì sao, không chỉnh số.

**5d. Bất thường và ngưỡng cảnh báo.** Ngưỡng = phân vị 95 (P95) của CO theo từng ô và từng tháng trên 2 năm (`percentile_approx`).
Ô–tháng có dưới 10 quan sát thì dùng ngưỡng của vùng. Kiểm tra lại: trong các ô–ngày vượt ngưỡng, bao nhiêu phần trăm có điểm cháy trong 50 km
từ 0 đến 2 ngày trước, so với tỉ lệ đó ở các ô–ngày bình thường. Output: bảng `nguong_p95` (tối đa 11.248 × 12 ≈ 135 nghìn dòng) cho GĐ06.

## 9. GĐ06: Streaming gần thực và cảnh báo

**Mục tiêu.** File NRT mới → Kafka → Spark Structured Streaming → so ngưỡng P95 → cảnh báo, chạy thật nhiều ngày; thêm chế độ phát lại dữ liệu cũ
để đo thông lượng.

**Input → output.**

- Input: S5P NRT ~2–3 file/ngày qua VN (8 file trong 3 ngày khảo sát), 22–36 MB/file, ~20–30 nghìn điểm trong khung mỗi file;
  FIRMS NRT trung bình ~330 điểm cháy/ngày (241 nghìn / 731 ngày), mùa khô cao hơn nhiều. Hai cách lấy: file 24 giờ khu vực Đông Nam Á
  công khai, không cần khoá, trễ ~3 giờ (dùng NOAA-20/21 vì feed S-NPP từng trống ngày 30/11/2026); hoặc API theo khung toạ độ, cần khoá MAP_KEY miễn phí
  (đúng chữ "NRT qua API" ở slide 6). Mặc định dùng file công khai, có khoá thì thêm API làm nguồn dự phòng.
- Output: topic `s5p_nrt`, `firms_nrt`, `canh_bao`; `/co_vetinh/stream/s5p_nrt/` (Parquet theo ngày), `/co_vetinh/stream/canh_bao/`.

**Phương án kiến trúc.**

| | A. Kafka + Structured Streaming (chọn, đúng slide 13) | B. Producer ghi file lên HDFS, Spark đọc thư mục | C. Script chạy định kỳ, không streaming |
|---|---|---|---|
| Đúng đề xuất | có | một nửa | không |
| Phát lại dữ liệu | dễ (đọc lại offset) | được | phải tự viết |
| RAM thêm | Kafka (~1 GB, ước lượng) | không | không |
| Độ trễ trong hệ thống | giây | giây đến phút | theo chu kỳ chạy |

Producer: hỏi CMR mỗi 10 phút tìm file NRT mới qua khung VN, bỏ file đã nhận (lưu danh sách), tải file, tách điểm ảnh trong khung, gửi vào Kafka dạng JSON.
Spark: đọc topic, lọc qa, gán ô 0,1°, gộp theo ô và lượt bay, ghép bảng ngưỡng (broadcast), ghi Parquet và đẩy ô vượt ngưỡng ra topic `canh_bao`.

**Thí nghiệm (chạy ở chế độ phát lại, dùng file OFFL 2025 để có đủ tải).**

- E1, cỡ bản ghi Kafka: một điểm ảnh mỗi bản ghi so với gói 500 điểm mỗi bản ghi. Đo bản ghi/giây và độ trễ.
- E2, chu kỳ micro-batch: trigger 5 giây, 30 giây, và `availableNow`.

**Kỳ vọng (ước lượng).** Độ trễ từ lúc vệ tinh chụp đến lúc có cảnh báo khoảng 1–1,5 giờ, phần lớn là của NASA (0,9 giờ đã đo) cộng chu kỳ hỏi 10 phút.
Phần trong hệ thống (từ lúc file xuất hiện trên CMR đến lúc ghi xong cảnh báo) dưới 3 phút: tải 25–35 MB, tách điểm ảnh, một micro-batch.
Chế độ phát lại: ít nhất 5.000 bản ghi/giây qua Kafka + Spark trên một máy (con số thận trọng, chưa đo).

**Chỉ số.** Độ trễ từng chặng (giờ chụp → giờ lên CMR → giờ producer nhận → giờ vào Kafka → giờ Spark ghi xong), mỗi bản ghi mang theo các mốc giờ;
`inputRowsPerSecond`, `processedRowsPerSecond`, thời gian mỗi batch (lấy từ `StreamingQueryProgress`); độ trễ consumer; số cảnh báo/ngày; số file NRT bị lỡ so với CMR.

**Đạt khi.** Chạy liên tục ít nhất 3 ngày (~8 file NRT) không lỡ file nào có trong CMR; cảnh báo sinh ra trùng khớp khi chạy lại cùng file bằng batch;
có số đo thông lượng ở chế độ phát lại.

**Rủi ro.** File FIRMS 24 giờ của một vệ tinh có thể trống (đã gặp với S-NPP), nên đọc cả NOAA-20 và NOAA-21; có ngày không có quỹ đạo NRT nào qua VN hoặc mây che gần hết; máy phải bật liên tục nhiều ngày
(nếu không được thì chạy thật những ngày có thể, phần còn lại demo bằng phát lại và ghi rõ).

## 10. GĐ07: Trực quan và dashboard

**Mục tiêu.** Hình cho báo cáo (bản đồ CO theo mùa, bản đồ cụm, chuỗi thời gian theo vùng, CO so với điểm cháy, kết quả mô hình, các thí nghiệm hiệu năng)
và một app dashboard xem được kết quả và mọi chỉ số trong `metrics/so_do.jsonl`. App làm ở giai đoạn sau.

**Phương án app.**

| | Streamlit | React + FastAPI | Grafana / Superset |
|---|---|---|---|
| Có sẵn | Streamlit 1.58 đã cài (Python Windows) | đã làm ở đồ án môn lý thuyết | chưa có |
| Ngôn ngữ | Python, cùng với pipeline | JS + Python | cấu hình, SQL |
| Đọc Parquet / JSONL | trực tiếp | qua API tự viết | cần nguồn dữ liệu SQL |
| Công làm | ít | nhiều | vừa, khó tuỳ biến bản đồ |

Hướng chọn Streamlit, chốt khi bắt đầu GĐ07. Bản đồ tĩnh dùng cartopy (đã cài). Bản đồ nào cũng phải thể hiện quần đảo Hoàng Sa, Trường Sa
(khung dữ liệu lon 102,1–109,5 không phủ tới hai quần đảo nên phải vẽ thêm).

**Chỉ số.** Thời gian mở trang; mọi `chi_so` trong `metrics/` đều có chỗ xem; độ tươi của cảnh báo (phút từ lúc tạo đến lúc hiện).

**Đạt khi.** Mỗi tiêu chí môn có ít nhất một trang hoặc biểu đồ làm minh chứng; dashboard chạy được bằng một lệnh.

## 11. GĐ08: Báo cáo và demo

Word, PPT, demo theo QD môn. Nguồn viết báo cáo: nhật ký `docs/nhat-ky/`, quyết định `docs/quyet-dinh/`, hình `docs/hinh/`, số đo `metrics/`.
Bảng phân công thật (ai làm gì, bao nhiêu) lấy từ nhật ký để chấm tiêu chí 6.
Phần hạn chế của báo cáo không nêu cấu hình phần cứng của riêng một máy; số đo môi trường để trong nhật ký.

## 12. Đối chiếu 6 tiêu chí của môn

| Tiêu chí (điểm) | Đáp ứng ở | Minh chứng sẽ có |
|---|---|---|
| 1. Tính ứng dụng (1) | GĐ02, 05, 06 | dữ liệu vệ tinh thật trên VN; câu trả lời cho 3 câu hỏi ở slide 3; cảnh báo chạy thật |
| 2. Lưu trữ và xử lý phân tán (2) | GĐ01, 03, 04, 06 | HDFS 4 DataNode, replication, Parquet theo ngày; Spark on YARN; thí nghiệm định dạng, phân vùng, executor |
| 3. Mô hình xử lý (2,5) | GĐ04, 05, 06 | Spark SQL, K-Means, hồi quy (LR, RF, GBT), phát hiện bất thường, Structured Streaming |
| 4. Trực quan hoá (2,5) | GĐ07 (và hình ở mọi giai đoạn) | bản đồ, biểu đồ, dashboard |
| 5. Trình bày báo cáo (1) | GĐ08 (nguồn: nhật ký) | Word, PPT, demo |
| 6. Phân công nhóm (1) | GĐ08 | bảng phân công theo slide 5 kèm việc thật đã làm |

## 13. Rủi ro chung

| Rủi ro | Ảnh hưởng | Cách xử lý |
|---|---|---|
| Ổ F: còn ~20 GB, C: ~7,5 GB | không đủ chỗ nếu giữ hết file thô | Harmony cắt khung VN; tải tháng nào chuyển tháng đó; chỉ giữ 3 tháng .nc; không ghi gì lên C: |
| RAM | dịch vụ bị kill, job chậm | đo RAM ở GĐ01; không bật mọi dịch vụ cùng lúc; tắt ứng dụng khác khi chạy |
| Token Earthdata hết hạn, Harmony báo 403 giả | dừng tải | thử lại có giãn cách (script đã có); tạo token mới khi hết hạn |
| File FIRMS 24 giờ trống hoặc đổi đường dẫn | thiếu điểm cháy gần thực | đọc nhiều vệ tinh; có MAP_KEY thì chuyển sang API |
| Quota Open-Meteo | thiếu thời tiết | đo lượt gọi trước; dùng lưới thưa hơn; dùng gió ECMWF trong file S5P |
| Mây che (có ngày chỉ 4% điểm dùng được) | bảng ô–ngày thủng lỗ | luôn ghi độ phủ; tổng hợp theo tuần/tháng khi cần |
| Ranh giới hành chính | tổng hợp theo tỉnh cần file ranh giới; từ 01/07/2025 cả nước còn 34 tỉnh, thành | phân tích chính theo ô lưới và 4 vùng định bằng khung toạ độ; theo tỉnh chỉ làm nếu có file ranh giới phù hợp |
| Khoá, tài khoản lọt vào mã | lộ khoá | đọc từ biến môi trường hoặc file ngoài repo; `.gitignore` chặn |

## 14. Việc cần chủ quyết

1. **FIRMS MAP_KEY (tuỳ chọn)**: không bắt buộc vì đã có file 24 giờ công khai. Đề xuất vẫn đăng ký (miễn phí) để có API làm dự phòng và đúng slide 6;
   lưu ngoài repo, ví dụ biến môi trường `FIRMS_MAP_KEY`.
2. **RAM cho WSL**: hiện WSL nhận mặc định một nửa RAM. Đề xuất tạo `%USERPROFILE%\.wslconfig` với `memory=10GB`, `swap=4GB` khi chạy cả Kafka + Spark;
   đổi lại Windows còn ít RAM hơn. Hoặc giữ nguyên và không bật Airflow.
3. **Lưới thời tiết**: mặc định 0,5° (~130 điểm). Muốn 0,25° (~450 điểm) thì chấp nhận tải lâu hơn, tuỳ quota đo được ở GĐ02.
4. **Lịch**: slide 16 ghi tuần 1 ba lần rồi tuần 2 ba lần, còn lời thuyết trình nói 6 tuần. Kế hoạch này theo lời thuyết trình (6 tuần kể từ khi đề xuất được duyệt):
   tuần 1 môi trường; tuần 2 thu thập và Parquet; tuần 3–4 phân tích, học máy; tuần 5 streaming; tuần 6 dashboard, báo cáo, demo.
   Cần biết đề xuất đã được duyệt chưa và hạn nộp để đổi sang ngày cụ thể.

## 15. Ghi số đo thế nào

Mọi số đo ghi vào `metrics/so_do.jsonl` bằng `pipeline/tools/ghi_so_do.py` (cách dùng ở đầu file script), mỗi dòng có giai đoạn, thí nghiệm,
phương án, chỉ số, nhãn, giá trị, đơn vị. Nhật ký giai đoạn chép bảng số từ đây; hình vẽ bằng lệnh `ve` của cùng script; dashboard đọc cùng file.
Một thí nghiệm so sánh nên chạy mỗi phương án ít nhất 3 lần, cùng một lần chạy (`lan_chay`), để có trung bình và độ lệch.
