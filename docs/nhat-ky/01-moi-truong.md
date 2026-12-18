# 01 · Dựng môi trường HDFS, YARN, Spark

Người làm: Nhóm 7 (phần việc của Đăng theo slide 5) · Bắt đầu: 2026-12-10 · Xong: 2026-12-10 · Kế hoạch: `docs/KE_HOACH.md` mục 4

## (a) Trước khi làm

**Chốt hướng gì.** Dùng lại WSL Ubuntu-22.04 có sẵn (QD-001): HDFS 4 DataNode bằng `~/start-4nodes.sh`, YARN, Spark 3.5.1 (pip) chạy trên YARN.
Cài thêm `h5py pyarrow pandas` trong WSL (đã được duyệt). Viết `pipeline/infra/` để bật, tắt, kiểm tra cụm theo thứ tự và tự ghi số đo.
Chỉ tạo `.wslconfig` nếu đo thấy thiếu RAM thật (đã được duyệt với điều kiện sao lưu file cũ và ghi cách hoàn tác).

**Các phương án đã so.**

| Việc | Phương án | Chọn? | Vì sao |
|---|---|---|---|
| Nơi chạy | WSL có sẵn / Docker Compose / Hadoop bản Windows | WSL | QD-001 |
| Cấu hình YARN | NodeManager 4096 MB, 2 vcore (bài tuần 2) / 6144 MB, 4 vcore | bắt đầu 4096/2, đo rồi mới nâng | WSL chỉ có ~7,6 GB, còn HDFS 5 tiến trình Java |
| Chạy Spark | local[4] / YARN | đo cả hai | xem YARN tốn thêm bao nhiêu thời gian khởi động |
| Nạp jar Spark lên YARN | mặc định (mỗi lần submit nén + tải thư mục `jars`) / `spark.yarn.archive` trên HDFS | đo cả hai | |

**Input → output dự kiến.** Input: phần mềm có sẵn (Hadoop 3.3.6, PySpark 3.5.1, Kafka 4.1.2, Java 8/17), ~0,2 GB thư viện Python cài thêm.
Output: `pipeline/infra/{bat,tat,kiem_tra}.sh`; `yarn-site.xml` có giới hạn RAM/vcore (bản cũ sao lưu); thư mục `hdfs:///co_vetinh/`;
bảng thời gian bật và RAM từng tiến trình; thời gian SparkPi local và YARN.

**Kỳ vọng và vì sao (ước lượng).**

- Bật HDFS + YARN dưới 2 phút (script đồ án cũ chờ safe mode tối đa 180 giây và chạy được).
- RAM nền của HDFS (1 NameNode + 4 DataNode) + YARN (RM + NM): khoảng 2–3 GB (mỗi tiến trình Java vài trăm MB).
- SparkPi local[4] dưới 20 giây; trên YARN dưới 60 giây.
- `spark.yarn.archive` rút ngắn thời gian submit lên YARN vài chục giây, vì không phải nén và tải lại ~300 MB jar mỗi lần.

**Sẽ đo gì, đo thế nào.**

| Chỉ số (`chi_so`) | Cách đo | Lặp |
|---|---|---|
| `thoi_gian_bat` theo dịch vụ (s) | `bat.sh` ghi giờ trước/sau từng bước | 1 lần bật nguội |
| `ram_rss` theo tiến trình (MB) | `ps -o rss` các tiến trình Java | sau khi bật, và lúc chạy job |
| `ram_wsl_dung`, `ram_wsl_trong` (MB) | `free -m` | như trên |
| `thoi_gian_chay` SparkPi | `bam_gio`, phương án `local4`, `yarn_mac_dinh`, `yarn_archive` | 3 lần mỗi phương án |
| `so_datanode_song`, `hdfs_dung_luong` | `hdfs dfsadmin -report` | 1 lần |

**Đạt khi.** 4 DataNode sống; YARN chạy được Spark với ít nhất 2 executor; Spark đọc/ghi được `hdfs:///co_vetinh/`;
lúc HDFS + YARN + 1 job Spark cùng chạy, WSL còn trống ít nhất 1 GB.

## (b) Đã làm gì

| Thời điểm (10/12/2026) | Việc | Lệnh / cấu hình | Kết quả |
|---|---|---|---|
| 18:58 | Cài thư viện trong WSL | `pip3 install --user --no-cache-dir h5py pyarrow pandas` | 8 giây; h5py 3.16.0, pyarrow 25.0.1, pandas 2.3.3; chiếm thêm 235 MB trong WSL |
| 18:59 | Viết `pipeline/infra/` | `moi_truong.sh`, `bat.sh`, `tat.sh`, `kiem_tra.sh`, `cai_yarn.sh`, `tao_spark_archive.sh`, `do_spark_pi.sh`; job `pipeline/jobs/kiem_tra_spark.py` | |
| 19:00 | Cấu hình YARN | `bash pipeline/infra/cai_yarn.sh` (chép `pipeline/infra/yarn-site.xml`, sao lưu bản cũ thành `yarn-site.xml.truoc-do-an-co`) | NodeManager 4096 MB / 2 vcore, cấp phát tối thiểu 128 MB, tắt kiểm tra bộ nhớ ảo |
| 19:00 | Bật cụm lần đầu | `GHI_SO_DO=1 bash pipeline/infra/bat.sh` | HDFS 51,4 s (4 DataNode), YARN 8,6 s |
| 19:01 | Tạo thư mục dự án trên HDFS | `hdfs dfs -mkdir -p /co_vetinh` | thư mục cũ của đồ án môn trước (`/co`, `/live`, `/raw`...) giữ nguyên |
| 19:02 | Đưa jar Spark lên HDFS | `bash pipeline/infra/tao_spark_archive.sh` | zip 323 MB, 7 s |
| 19:02–19:12 | Đo SparkPi lần 1 | `do_spark_pi.sh` | local chạy được; **YARN treo**: ResourceManager đã tắt lúc 19:01:43, đúng lúc phiên `wsl.exe` đầu tiên kết thúc |
| 19:13 | Sửa lỗi | `bat.sh` bật RM/NM (và Kafka) bằng `setsid nohup ... &` | YARN sống qua các phiên |
| 19:15–19:20 | Đo SparkPi 3 cách × 3 lần + RAM khi job chạy | `GHI_SO_DO=1 bash do_spark_pi.sh`; job `--giu 45` rồi `kiem_tra.sh` | WSL chỉ còn **986 MB** khi job chạy, dưới ngưỡng 1 GB |
| 19:25 | Giới hạn heap daemon Hadoop | `bat.sh` bật trực tiếp từng daemon HDFS (không qua ssh) với `HDFS_NAMENODE_OPTS=-Xmx512m`, `HDFS_SECONDARYNAMENODE_OPTS=-Xmx256m`, `HDFS_DATANODE_OPTS=-Xmx256m`, `YARN_RESOURCEMANAGER_OPTS=-Xmx512m`, `YARN_NODEMANAGER_OPTS=-Xmx384m`; jar Spark trên HDFS hạ về 1 bản sao | xem (c) |
| 19:27–19:31 | Tắt, bật lại, đo lại | `tat.sh`; `GHI_SO_DO=1 bash bat.sh`; `kiem_tra.sh`; `PHUONG_AN=yarn_archive HAU_TO=_heap_nho do_spark_pi.sh` | WSL còn **2.590 MB** khi job chạy |

Không tạo `.wslconfig`: sau khi giới hạn heap, RAM đủ theo tiêu chí (điều phối cho phép tạo chỉ khi thiếu RAM thật).
Hoàn tác cấu hình YARN: `cp ~/hadoop/etc/hadoop/yarn-site.xml.truoc-do-an-co ~/hadoop/etc/hadoop/yarn-site.xml` rồi bật lại YARN.
Hoàn tác cách bật HDFS: `HEAP_NHO=0 bash pipeline/infra/bat.sh` quay về `~/start-4nodes.sh` như cũ.

## (c) Số đo

Lệnh xem: `python pipeline/tools/ghi_so_do.py xem --giai-doan 01`.

| Thí nghiệm | Phương án | Chỉ số | Giá trị | Số lần |
|---|---|---|---|---|
| `bat_cum` | heap mặc định | thời gian bật HDFS (4 DataNode, hết safe mode) | 51,4 s | 1 |
| `bat_cum` | heap mặc định | thời gian bật YARN | 7,2–8,6 s | 2 |
| `bat_cum` | heap_nho | thời gian bật HDFS / YARN | 47,4 s / 7,4 s | 1 |
| `spark_pi` | local4 | thời gian chạy | 11,5 s (lệch 0,0) | 3 |
| `spark_pi` | yarn_mac_dinh | thời gian chạy | 32,3 s (26,1–38,3) | 3 |
| `spark_pi` | yarn_archive | thời gian chạy | 24,3 s (23,0–26,9) | 3 |
| `spark_pi` | yarn_archive_heap_nho | thời gian chạy | 26,8 s (25,3–27,6) | 3 |
| `ram_tien_trinh` | cụm nghỉ, heap mặc định / heap_nho | tổng RSS Java | 3.413 / 2.281 MB | 1 |
| `ram_tien_trinh` | cụm nghỉ, heap mặc định / heap_nho | WSL còn dùng được | 3.979 / 5.113 MB | 1 |
| `ram_tien_trinh` | job YARN chạy, heap mặc định / heap_nho | tổng RSS Java | 6.204 / 4.760 MB | 1 |
| `ram_tien_trinh` | job YARN chạy, heap mặc định / heap_nho | WSL còn dùng được | **986 / 2.590 MB** | 1 |
| `ram_tien_trinh` | job YARN chạy, heap mặc định → heap_nho | RSS ResourceManager / NodeManager | 849 → 425 / 774 → 367 MB | 1 |

Khác: WSL có 7.783 MB RAM, 2 GB swap (chưa dùng tới). HDFS báo còn trống 3,70 TB vì đọc dung lượng ảo của đĩa WSL (1 TB × 4 DataNode);
chỗ thật bị giới hạn bởi ổ F:, phải tự theo dõi.

## (d) Hình

![Thời gian chạy job Spark: local và YARN](../hinh/01-thoi-gian-spark.png)
![RAM WSL còn dùng được ở từng trạng thái](../hinh/01-ram-wsl-con-trong.png)
![RAM từng tiến trình Java khi job chạy](../hinh/01-ram-tung-tien-trinh.png)

- Hình 1: cùng một job, YARN chậm hơn local khoảng 13–21 giây vì phải xin container, khởi động ApplicationMaster và executor. Đặt sẵn jar trên HDFS bớt được ~8 giây mỗi lần.
- Hình 2: cột quan trọng là "khi_chay_job_yarn": từ 986 MB lên 2.590 MB nhờ giới hạn heap.
- Hình 3: ResourceManager, NodeManager, NameNode, DataNode đầu tiên giảm mạnh nhất; tiến trình Spark giữ nguyên.

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Bật HDFS + YARN dưới 2 phút | 51,4 + 8,6 ≈ 60 s | Đạt | phần lớn là chờ NameNode ra khỏi safe mode |
| RAM nền HDFS + YARN khoảng 2–3 GB | 3,4 GB (heap mặc định), 2,3 GB (heap nhỏ) | Đạt một phần | heap mặc định của Java 8 lấy theo 1/4 RAM nên daemon phình hơn dự đoán; giới hạn heap thì đạt |
| SparkPi local dưới 20 s, YARN dưới 60 s | 11,5 s và 24–32 s | Đạt | |
| `spark.yarn.archive` bớt "vài chục giây" | bớt 8,0 s (25%) | Đạt một phần | ít hơn dự đoán vì nén và tải 323 MB trong cùng máy khá nhanh; độ dao động cũng giảm |
| 4 DataNode sống, YARN cấp ≥ 2 executor, Spark đọc/ghi được HDFS | đúng cả ba | Đạt | |
| Khi job chạy WSL còn ≥ 1 GB | 986 MB (mặc định) → 2.590 MB (heap nhỏ) | Đạt | đạt sau khi giới hạn heap, không cần `.wslconfig` |

## (f) Bài học, việc tiếp

- Lệnh `yarn --daemon start` gọi từ `wsl.exe` bị tắt theo phiên; daemon phải chạy bằng `setsid nohup`. HDFS bật qua ssh nên không bị.
  Mất ~10 phút vì job YARN đầu tiên đứng chờ kết nối tới ResourceManager đã tắt.
- Heap mặc định làm 9 tiến trình Java chiếm gần hết RAM WSL. Giới hạn heap daemon là cách rẻ nhất, không đụng tới Windows (QD-007).
- Giới hạn heap làm job nhỏ chậm hơn ~2,5 s (24,3 → 26,8 s), nằm trong mức dao động giữa các lần chạy; chấp nhận được.
- Đĩa ảo WSL tăng từ 10,68 lên 13,67 GB trong giai đoạn này (jar Spark từng để 4 bản sao, mỗi lần submit kiểu mặc định tải lên ~300 MB, thư viện Python).
  Đĩa ảo không tự co khi xoá; từ GĐ03 phải theo dõi sát.
- Việc tiếp: GĐ02 thu thập (đã bắt đầu song song từ 19:10).
