# Hướng dẫn cài đặt, chạy và nộp bài

Dành cho người chưa từng chạy hệ thống, kể cả trên máy khác máy demo. Máy demo đã cài sẵn mọi thứ: chỉ cần mục 4 (hoặc `docs/HUONG_DAN_DEMO.md`).
Lời thuyết trình và các bước demo trong buổi bảo vệ ở `KICH_BAN_THUYET_TRINH.md`; ai làm gì ở `PHAN_CONG.md`.

## 1. Hệ thống gồm gì

| Phần | Chạy ở đâu | Thư mục |
|---|---|---|
| Thu thập dữ liệu | Python trong WSL (hoặc Windows) | `pipeline/thu_thap/` |
| HDFS 4 DataNode, YARN, Spark 3.5.1, Kafka 4.1.2 | WSL Ubuntu 22.04 | `pipeline/infra/` (bật, tắt, nộp job) |
| Job Spark batch | trên YARN | `pipeline/jobs/` |
| Streaming | producer Python + consumer Spark trên YARN | `pipeline/stream/` |
| Dashboard | Python trên Windows, cổng 8765 | `app/` |
| Số đo | file JSONL | `metrics/so_do.jsonl` |

## 2. Cài đặt trên máy mới

Cần khoảng 8 GB RAM trống cho WSL khi chạy Spark (đo được: lúc job YARN chạy, các tiến trình Java dùng ~4,8 GB) và 5 GB đĩa trống.

1. **WSL Ubuntu 22.04** (PowerShell quyền admin): `wsl --install -d Ubuntu-22.04`.
2. **Java** trong Ubuntu: `sudo apt install -y openjdk-8-jdk openjdk-17-jdk` (Hadoop chạy Java 8, Kafka 4.x cần Java 17; đường dẫn đặt trong `pipeline/infra/moi_truong.sh`).
3. **Hadoop 3.3.6** giải nén vào `~/hadoop`, cấu hình pseudo-distributed như bài thực hành tuần 2 (`fs.defaultFS = hdfs://localhost:9000`), ssh không mật khẩu tới localhost.
   Bốn DataNode: script `~/start-4nodes.sh` của máy demo tạo 4 thư mục dữ liệu và 4 bộ cổng (9866/9864, 9896/9894...). Máy khác có thể dùng 1 DataNode; mọi job vẫn chạy, chỉ thí nghiệm nhân bản là khác.
   Cấu hình YARN của đồ án: `bash pipeline/infra/cai_yarn.sh` (chép `pipeline/infra/yarn-site.xml`: NodeManager 4096 MB, 2 vcore, sao lưu file cũ).
4. **Python trong Ubuntu**: `pip3 install --user pyspark==3.5.1 h5py pyarrow pandas kafka-python requests`.
5. **Gói Spark–Kafka** (cho streaming): 4 jar trong `~/.ivy2/jars` (tên jar ở cuối `pipeline/infra/spark_nop.sh`). Cách lấy một lần:
   `spark-submit --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.1 ...` tự tải về đúng thư mục này.
6. **Kafka 2.13-4.1.2** giải nén vào `~/kafka`, chế độ KRaft (`kafka-storage.sh format` một lần theo tài liệu Kafka).
7. **Đặt jar Spark lên HDFS** (bớt ~8 s mỗi job): `bash pipeline/infra/tao_spark_archive.sh`.
8. **Python trên Windows** (dashboard): `pip install -r app/requirements.txt` (Starlette, Uvicorn, PyArrow). Vẽ hình cần thêm `matplotlib cartopy`;
   dựng báo cáo, slide cần `python-docx python-pptx pywin32 pymupdf` và Microsoft Office.
   Dự báo ngày mai cần một Python có `scikit-learn joblib numpy pandas pyarrow` (máy demo dùng sẵn Python 3.13: `py -3.13`);
   `demo_stream.sh` gọi nó qua WSL bằng đường dẫn trong biến `PY_DU_BAO`.
9. **Tài khoản** (chỉ khi tải lại dữ liệu): tạo token NASA Earthdata, lưu vào `%USERPROFILE%\.earthdata_token` (Windows) hoặc `~/.earthdata_token` (WSL);
   trong Earthdata chấp nhận EULA Copernicus Sentinel và cấp quyền ứng dụng "NASA GESDISC DATA ARCHIVE". Không in, không chép, không commit token.

Kiểm tra: `bash pipeline/infra/bat.sh` in `DataNode sống: 4` (hoặc 1) và `NodeManager RUNNING`; mở http://localhost:9870 và http://localhost:8088.

## 3. Chạy từ đầu (có tải dữ liệu)

Trong Ubuntu, tại thư mục đồ án (máy demo: `cd /mnt/f/HK1_Nam04/TH_BigData`):

```bash
bash pipeline/infra/bat.sh                                               # ~1 phút
python3 pipeline/thu_thap/tai_s5p.py --tu 2024-01 --den 2025-12 --song-song 4 --cho-ket 240   # ~77 phút, 488 MB
python3 pipeline/thu_thap/tai_firms.py                                   # ~2 phút
python3 pipeline/thu_thap/tai_open_meteo.py --loai thoi_tiet --buoc 0.5  # ~68 phút (giới hạn 5.000 lượt/giờ của Open-Meteo)
python3 pipeline/thu_thap/tai_open_meteo.py --loai cams --buoc 1.0       # ~4 phút
bash pipeline/chay_tat_ca.sh --bo-qua-tai                                # ~28 phút: HDFS → Parquet → o_ngay → GĐ05 → app → kiểm số dòng
```

Thời gian ghi bên cạnh là số đo ngày 10–11/12/2026 trên máy demo. Ranh giới GADM 4.1 (`data/raw/ranh_gioi/`) tải tay một lần từ https://gadm.org/.
Đã có dữ liệu thì bỏ qua các lệnh tải. Cuối `chay_tat_ca.sh` phải in `KIEM_TRA KHOP HET 27,839,319 dong da dem`.

## 4. Chạy hằng ngày và demo

| Việc | Lệnh | Thời gian (đo) |
|---|---|---|
| Bật cụm | `bash pipeline/infra/bat.sh` | 45–55 s |
| Chạy rút gọn để trình diễn | `bash pipeline/chay_tat_ca.sh --bo-qua-tai --giai-doan 04,app,kt` | 5,6 phút |
| Chỉ kiểm số dòng 8 bảng | `bash pipeline/chay_tat_ca.sh --bo-qua-tai --giai-doan kt` | 46 s |
| Bật streaming, dữ liệu thật | `bash pipeline/infra/demo_stream.sh bat_that` | ~2,5 phút từ khi cụm tắt (đo 147 s); nạp bù 3 ngày chạy nền thêm 3–4 phút |
| Bật streaming, phát lại 03/2025 (dự phòng) | `bash pipeline/infra/demo_stream.sh bat` | ~35 s |
| Xem trạng thái streaming | `bash pipeline/infra/demo_stream.sh trang_thai` | |
| Huấn luyện lại mô hình dự báo, đánh giá 1–7 ngày và chọn tầm (PowerShell) | `py -3.13 pipeline/du_bao/huan_luyen.py` | 253 s |
| Chạy dự báo trên dữ liệu thật mới nhất (PowerShell; `bat_that` tự gọi sau mỗi lượt bay) | `py -3.13 pipeline/du_bao/chay_nrt.py` | ~8 s |
| Dashboard (PowerShell trên Windows) | `powershell -ExecutionPolicy Bypass -File .\app\chay.ps1` → http://127.0.0.1:8765 | ~3 s |
| Tắt streaming, tắt cụm | `bash pipeline/infra/demo_stream.sh tat` rồi `bash pipeline/infra/tat.sh` | ~25 s |

Trang web: HDFS http://localhost:9870 · YARN http://localhost:8088 · Spark UI của luồng `http://localhost:8088/proxy/<application_id>/`
(dòng cuối của `demo_stream.sh bat` in sẵn link; không dùng `localhost:4040`).

Chạy lệnh bash từ PowerShell một dòng: `wsl -d Ubuntu-22.04 -- bash -c "cd /mnt/f/HK1_Nam04/TH_BigData && bash pipeline/infra/demo_stream.sh bat_that"`.
Chế độ dữ liệu thật cần mạng và token Earthdata (`~/.earthdata_token` trong WSL hoặc trong thư mục người dùng Windows). Lượt bay qua VN mỗi ngày chụp khoảng 12:45–14:30,
có trên NASA sau 45–60 phút; muốn có lượt của chính ngày demo thì bật trước và xem sau khoảng 14:30.

## 5. Lỗi hay gặp

Bảng đầy đủ ở cuối `docs/HUONG_DAN_DEMO.md`. Thêm một lỗi gặp ngày 17/12/2026:

| Triệu chứng | Nguyên nhân | Cách xử lý |
|---|---|---|
| Streaming đang chạy mà dashboard ghi "Demo streaming đang tắt" | đồng hồ WSL chạy nhanh hơn Windows (đo được 18 s), số đo mới nhất "ở tương lai" | đã sửa trong `app/sources.py` (chấp nhận lệch tới 120 s); nếu vẫn lệch nhiều: `wsl --shutdown` rồi bật lại để WSL đồng bộ giờ |

## 6. Đóng gói source code nộp Classroom

Nộp code, tài liệu và số đo; **không** nộp dữ liệu tải về (`data/raw`, 642 MB, tải lại được bằng mục 3), `ISO/`, `VirtualMachine/`, bài tập tuần, khoá.
PowerShell, tại thư mục đồ án:

```powershell
$ra = "$env:USERPROFILE\Desktop\Nhom4_14DHTH05_SourceCode.zip"
$tam = Join-Path $env:TEMP "nhom4_nop"; Remove-Item $tam -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory $tam | Out-Null
robocopy pipeline "$tam\pipeline" /E /XD .git __pycache__ /NFL /NDL /NJH /NJS | Out-Null
robocopy app "$tam\app" /E /XD __pycache__ /NFL /NDL /NJH /NJS | Out-Null
robocopy metrics "$tam\metrics" /E /NFL /NDL /NJH /NJS | Out-Null
robocopy docs "$tam\docs" /E /XD tuan02 tuan03 tuan04 /XF *.docx 01__HUIT_PRACTICE_BIGDATA_21112026.pdf 14DHTH05_* /NFL /NDL /NJH /NJS | Out-Null
Copy-Item docs\bao-cao\*.docx "$tam\docs\bao-cao\"
Copy-Item AGENTS.md $tam
Compress-Archive -Path "$tam\*" -DestinationPath $ra -Force
"{0:N1} MB -> $ra" -f ((Get-Item $ra).Length / 1MB)
```

Trước khi nộp, mở file zip kiểm tra: không có file nào tên chứa `token`, `key`, `.env`. Nộp kèm: `docs/bao-cao/Nhom4_BaoCao_DoAn_BigData_CO.docx` (+ PDF),
`docs/bao-cao/Nhom4_Slide_BaoCao_BigData_CO.pptx` (+ PDF).

## 7. Dựng lại báo cáo và slide

Sửa số hay câu chữ thì sửa trong script rồi chạy lại (đừng sửa tay file .docx/.pptx, lần dựng sau sẽ ghi đè):

```powershell
python pipeline/tools/tao_bao_cao_word.py          # Word + PDF, Word tự cập nhật mục lục (~1–2 phút)
python pipeline/tools/tao_slide_bao_cao.py --pdf   # PPTX + PDF + KICH_BAN_THUYET_TRINH.md
python pipeline/tools/chup_minh_chung.py --app-id <application_id>   # chụp lại ảnh web khi cụm và streaming đang chạy
python pipeline/tools/ve_so_do_luong.py --thuc-te  # vẽ lại sơ đồ luồng với số đo thật
```
