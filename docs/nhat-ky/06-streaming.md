# 06 · Streaming gần thực và cảnh báo

Người làm: Nhóm 4 (phần việc của Sang theo slide 5) · Bắt đầu: 2026-12-11 · Xong: 2026-12-11 · Kế hoạch: `docs/KE_HOACH.md` mục 9

## (a) Trước khi làm

**Chốt hướng gì.** Kafka (có sẵn trong WSL, KRaft, Java 17) + Spark Structured Streaming, đúng slide 13. Vì hạn nộp gần, chạy chế độ **phát lại**:
producer đọc file S5P đã tải (một tháng 2025), tách điểm ảnh trong khung VN, gửi từng điểm ảnh vào topic `co_vetinh_s5p` như thể file vừa về.
Consumer Spark đọc topic, lọc qa > 0,5, gán ô 0,1°, gộp theo quỹ đạo × ô, so với ngưỡng P95 ô–tháng của GĐ05,
ghi cảnh báo ra HDFS `/co_vetinh/stream/canh_bao`, ra `data/app/stream/canh_bao.jsonl` cho app, và topic `co_vetinh_canh_bao`.
Mỗi micro-batch ghi số đo (số bản ghi, độ trễ, thời gian xử lý) vào `data/app/stream/so_do_stream.jsonl` và `metrics/`.
Có `pipeline/infra/demo_stream.sh bat|tat` để bật/tắt cả chuỗi bằng một lệnh.

**Các phương án đã so.**

| Việc | Phương án | Chọn? | Vì sao |
|---|---|---|---|
| Kiến trúc | Kafka + Structured Streaming / producer ghi file lên HDFS cho Spark đọc thư mục / script định kỳ | Kafka + SSS | đúng đề xuất, phát lại được theo offset |
| Nguồn dữ liệu | NRT thật (~2–3 file/ngày qua VN) / phát lại file OFFL đã có | phát lại | NRT thật quá thưa để đo thông lượng và để demo trong buổi bảo vệ; luồng code giống nhau, chỉ khác chỗ lấy file |
| Chu kỳ micro-batch | 5 s / 30 s | đo cả hai (thí nghiệm chính) | đánh đổi độ trễ và số lần chạy batch |
| Ghi kết quả | `foreachBatch` (gộp, so ngưỡng, ghi nhiều nơi) / nhiều sink riêng | `foreachBatch` | một chỗ tính cả cảnh báo lẫn số đo |

**Input → output dự kiến.** Input: 1 tháng S5P 2025 (~45 file, ~0,35–0,4 triệu điểm ảnh có giá trị, ước lượng theo tháng 01/2024 có 375.547 điểm).
Output: vài nghìn ô–quỹ đạo sau gộp; số cảnh báo khoảng 5% số ô–quỹ đạo (vì ngưỡng là P95), phân bố theo tháng.

**Kỳ vọng (ước lượng).**

- Thông lượng: producer + Kafka + Spark trên một máy xử lý ≥ 5.000 bản ghi/giây (con số thận trọng; Kafka 1 broker với bản ghi JSON nhỏ thường đạt hàng chục nghìn/giây).
- Độ trễ trong hệ thống (từ lúc producer gửi tới lúc ghi xong cảnh báo): trigger 5 s khoảng 5–15 s; trigger 30 s khoảng 20–45 s.
  Cộng độ trễ của NASA (0,9 giờ, đo ở GĐ00) thì cảnh báo thật đến sau ~1 giờ kể từ lúc vệ tinh chụp.
- Tỉ lệ ô–quỹ đạo vượt ngưỡng ~5% (đúng định nghĩa P95), cao hơn ở mùa khô.

**Sẽ đo gì.** Theo micro-batch: `so_ban_ghi`, `giay_xu_ly`, `do_tre_tb`, `do_tre_p95` (giây, từ lúc gửi tới lúc ghi xong), `so_canh_bao`;
tổng: `ban_ghi_moi_giay` của producer và consumer, theo trigger 5 s / 30 s.

**Đạt khi.** Phát lại 1 tháng không mất bản ghi (số bản ghi consumer nhận = số producer gửi); cảnh báo có trên HDFS và `data/app/stream/`;
có số đo cho 2 trigger; `demo_stream.sh` bật/tắt được.

## (b) Đã làm gì

| Thời điểm (11/12/2026) | Việc | Lệnh | Kết quả |
|---|---|---|---|
| 01:20–01:30 | Viết code | `pipeline/stream/producer_phat_lai.py` (kafka-python), `pipeline/stream/consumer_canh_bao.py` (Structured Streaming, `foreachBatch`), `pipeline/infra/{kafka_chung,thi_nghiem_stream,demo_stream}.sh`; `spark_nop.sh` tự thêm jar Spark–Kafka có sẵn trong `~/.ivy2/jars` (không tải gì mới); Kafka heap 512 MB | |
| 01:48–01:56 | Thí nghiệm 3 cấu hình | `bash pipeline/infra/thi_nghiem_stream.sh` (topic `co_vetinh_s5p` 3 partition, `co_vetinh_canh_bao` 1 partition; phát lại 03/2025: 45 file, 389.396 điểm ảnh) | xem (c) |
| 01:57 | Thử demo một lệnh | `demo_stream.sh bat` → 90 s → `trang_thai` → `tat` | bật trong 29 s; cảnh báo đổ về `data/app/stream/canh_bao.jsonl`, độ trễ 2–9 s; tắt sạch |
| 01:59 | Sửa lỗi giờ | `gio_quet_utc` đang theo giờ máy WSL (+07) vì Python đổi timestamp khi `collect`; định dạng lại ngay trong Spark (múi UTC), sửa 20.470 dòng đã ghi (trừ 7 giờ) | chạy lại demo: 05:55 UTC, đúng giờ vệ tinh qua |

Consumer chạy trên YARN (2 executor), đọc ngưỡng P95 từ `/co_vetinh/output/nguong_p95` (GĐ05), ghi điểm ảnh thô vào `/co_vetinh/stream/s5p`,
cảnh báo vào `/co_vetinh/stream/canh_bao` + topic `co_vetinh_canh_bao` + `data/app/stream/canh_bao.jsonl`.

## (c) Số đo

Lần chạy (cột `lan_chay` trong `metrics/so_do.jsonl`): 3 lần thí nghiệm trong mục này 20261211-014830-sh47899 (01:50–01:56, **trước khi áp mặt nạ đất liền VN**) ·
chạy lại toàn bộ và đếm số dòng 20261211-042617-chay-tat-ca · kiểm chéo stream–batch và lần chạy có mặt nạ VN 20261211-045444-sh27045 (mục (g)).

> **Ba lần đo trong mục này chạy TRƯỚC khi áp mặt nạ đất liền VN** (11/12 01:50–01:56): consumer cảnh báo mọi ô trong khung, gồm cả biển và nước láng giềng.
> Số cảnh báo 6.824 / 6.820 / 6.817 vì vậy không so trực tiếp được với lần có mặt nạ (1.717 cảnh báo, mục (g)). Độ trễ, thông lượng không bị ảnh hưởng.

Mỗi cấu hình phát lại cùng 389.396 bản ghi (03/2025), chạy 1 lần.

| Cấu hình | Producer gửi | Consumer nhận | Tốc độ producer | Số batch | Độ trễ TB | p95 lớn nhất | Xử lý 1 batch TB | Cảnh báo |
|---|---|---|---|---|---|---|---|---|
| trigger 5 s, 5.000 bản ghi/s | 389.396 | 389.396 | 5.000/s | 17 | **5,3 s** | 12,6 s | 2,6 s | 6.824 |
| trigger 30 s, 5.000 bản ghi/s | 389.396 | 389.396 | 5.000/s | 4 | 21,0 s | 35,7 s | 5,3 s | 6.820 |
| trigger 5 s, producer tối đa | 389.396 | 389.396 | **14.941/s** | 5 | 7,0 s | 15,5 s | 4,4 s | 6.817 |

Tỉ lệ ô–quỹ đạo vượt ngưỡng: 4,2% ở cả 3 lần (6.824 / 161.679). Số ô–quỹ đạo chênh nhẹ giữa các lần (161.425–161.679)
vì một quỹ đạo có thể bị cắt sang 2 micro-batch, nên một ô được gộp thành 2 phần.

## (d) Hình

![Độ trễ theo trigger](../hinh/06-do-tre.png)
![Độ trễ từng micro-batch](../hinh/06-do-tre-theo-batch.png)
![Thông lượng producer](../hinh/06-thong-luong.png)

- Độ trễ theo trigger: trigger 30 s có độ trễ TB 21,0 s, gấp 4 lần trigger 5 s (5,3 s); đẩy producer lên tối đa chỉ làm độ trễ TB tăng lên 7,0 s.
- Trigger 5 s: sau 2 batch đầu (khởi động), độ trễ ổn định 3–6 s. Trigger 30 s: độ trễ tăng dần theo batch (13 → 28 s) vì dữ liệu dồn chờ cả chu kỳ.
- Ở mức tối đa, producer Python là chỗ chậm nhất (~14.900 bản ghi/s), Spark vẫn theo kịp với độ trễ 7 s.

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Không mất bản ghi | 389.396 / 389.396 cả 3 lần | Đạt | |
| Thông lượng ≥ 5.000 bản ghi/s | 14.941/s (giới hạn ở producer), consumer theo kịp | Đạt | |
| Trigger 5 s: độ trễ 5–15 s | TB 5,3 s, p95 lớn nhất 12,6 s | Đạt | |
| Trigger 30 s: độ trễ 20–45 s | TB 21,0 s, p95 lớn nhất 35,7 s | Đạt | |
| Tỉ lệ vượt ngưỡng ~5% | 4,2% | Đạt | tháng 3 là mùa khô nhưng ngưỡng cũng tính riêng cho tháng 3 nên tỉ lệ vẫn quanh 5% |
| Cảnh báo có trên HDFS và `data/app/stream/`; demo bật/tắt được | có; `demo_stream.sh` bật 29 s, tắt sạch | Đạt | |
| Cảnh báo khớp khi chạy lại cùng file bằng batch | đã kiểm 11/12 (mục (g)): 100% cảnh báo batch có trong stream, 99,65% cảnh báo stream được batch xác nhận (1.709 / 1.715, có mặt nạ VN) | Đạt | 6 cảnh báo stream thừa do một quỹ đạo bị cắt sang 2 micro-batch |

## (f) Bài học, việc tiếp

- Chu kỳ micro-batch là nút chỉnh chính: 5 s cho độ trễ thấp mà mỗi batch chỉ tốn 2–3 s xử lý, chưa thấy lý do dùng chu kỳ dài.
- Gộp theo quỹ đạo trong từng micro-batch có thể chia đôi một quỹ đạo; muốn chính xác tuyệt đối cần cửa sổ theo thời gian quét (watermark) thay vì theo batch.
- Khi `collect` timestamp về Python, PySpark đổi sang giờ máy; phải định dạng chuỗi trong Spark trước.
- Phần NRT thật (hỏi CMR mỗi 10 phút, tải file mới) chưa nối vào producer; producer chỉ cần đổi nguồn file, phần còn lại giữ nguyên.
- Việc tiếp: GĐ07 dashboard (worker khác làm trong `app/`), GĐ08 báo cáo.

## (g) Bổ sung 11/12: chạy lại toàn bộ pipeline và kiểm chéo stream với batch

**Trước khi làm.**

- Viết `pipeline/chay_tat_ca.sh`: một lệnh chạy từ dữ liệu thô tới bảng cho app (raw → HDFS → Parquet → `o_ngay` → GĐ05 → `data/app/`),
  có cờ bỏ qua bước tải và cờ chọn giai đoạn; mỗi bước tự đo thời gian vào `metrics/` (giai đoạn 06, thí nghiệm `chay_lai_toan_bo`);
  cuối cùng đếm lại số dòng mọi bảng và so với lần chạy trước.
  Kỳ vọng (ước lượng, cộng các lần chạy riêng lẻ hôm qua): khoảng 25–30 phút, phần lâu nhất là đưa ~1.045 file .nc lên HDFS và GĐ05;
  số dòng phải khớp tuyệt đối (cùng dữ liệu thô, cùng code). Đưa file lên HDFS lần này dùng `hdfs dfs -put -t 8` (8 luồng) thay vì 1 luồng.
- Kiểm chéo cảnh báo: lấy cảnh báo của lần phát lại 03/2025 (trigger 5 s) và tính lại bằng batch trên cùng dữ liệu
  (`s5p_co` 03/2025, qa > 0,5, gộp theo quỹ đạo × ô, so ngưỡng P95). Kỳ vọng ≥ 95% ô–quỹ đạo vượt ngưỡng trùng nhau;
  phần lệch do một quỹ đạo bị cắt sang 2 micro-batch (đã thấy ở (c)).

**Đã làm.**

| Thời điểm (11/12) | Việc | Lệnh | Kết quả |
|---|---|---|---|
| 04:26–04:54 | Chạy lại toàn bộ, không tải lại | `bash pipeline/chay_tat_ca.sh --bo-qua-tai` | 28,2 phút; 8 bảng khớp tuyệt đối |
| 04:43 | Điều phối báo: màn gần thực của app có 7/8 cảnh báo ở biển, nước láng giềng | | consumer chưa dùng mặt nạ đất liền VN như batch |
| 04:45 | Sửa consumer | ghép bảng ô lưới, thêm `trong_vn`, `ty_le_dat_vn`, `tinh`, `vung_trong_tam`; mặc định chỉ cảnh báo ô có ≥ 50% đất liền VN (`--tat-ca-o` để tắt); vẫn đếm `so_vuot_nguong_moi_o` | |
| 04:55–05:00 | Kiểm chéo lần cũ; phát lại lần mới có mặt nạ; kiểm chéo lần mới | `jobs/kiem_cheo_stream.py`; `CAU_HINH="trigger_5s_vn|5 seconds|5000" RA=data/app/stream/thi_nghiem/vn bash pipeline/infra/thi_nghiem_stream.sh` | xem dưới |
| 05:01–05:05 | Làm mới dữ liệu demo cho app | chuyển demo cũ vào `data/app/stream/cu/`; demo mặc định 1.000 bản ghi/s (trước 300: 75 s không kịp ra cảnh báo nào) | 53 cảnh báo mới, đều trong VN |

**Số đo chạy lại toàn bộ** (giai đoạn 06, `chay_lai_toan_bo`):

| Bước | Giây | Bước | Giây |
|---|---|---|---|
| bật cụm | 54,4 | `o_ngay` + tổng hợp | 95,0 |
| đưa .nc lên HDFS (8 luồng) | 65,0 | nhân bản `o_ngay` | 77,7 |
| đưa CSV/JSON/ô lưới lên HDFS | 25,7 | GĐ05 phân tích | 597,7 |
| chuyển `s5p_co` | 198,8 | xuất cho app | 88,0 |
| chuyển FIRMS / thời tiết / CAMS | 32,8 / 32,0 / 28,1 | đếm số dòng | 32,6 |
| nhân bản 2 (3 bảng) | 363,2 | **tổng** | **1.694 (28,2 phút)** |

Số dòng (`kiem_tra_so_dong`): `s5p_co` 7.987.247, qa > 0,5 6.518.835, `firms` 241.457, `weather` 2.403.528, `cams_co` 736.848, `o_ngay` 3.297.596,
tổng điểm ảnh trong `o_ngay` 6.518.835, `nguong_p95` 134.973: **khớp cả 8**. Kết quả GĐ05 gần như y hệt: correlation và ngưỡng trùng;
11/70 chỉ số học máy (không kể thời gian và độ quan trọng đặc trưng) lệch nhẹ: silhouette k = 4–8, RMSE/MAE/R² của LR và GBT (RMSE GBT 0,007002 → 0,007004) vì lấy mẫu và khởi tạo K-Means phụ thuộc cách chia partition dù cố định seed;
kết luận không đổi (k = 2, GBT chỉ nhỉnh hơn mốc khí hậu).

**Kiểm chéo stream với batch** (phát lại 03/2025, trigger 5 s; batch = `s5p_co` cùng tháng, qa > 0,5, gộp theo quỹ đạo × ô, cùng ngưỡng P95):

| Lần chạy | Cách so | Cảnh báo batch | Cảnh báo stream | Chung | Khớp / batch | Khớp / stream | Ngoài đất liền VN |
|---|---|---|---|---|---|---|---|
| cũ (01:48, chưa lọc) | mọi ô | 6.802 | 6.822 | 6.799 | 99,96% | 99,66% | **74,9%** (5.109) |
| cũ | chỉ ô VN | 1.709 | 1.713 | 1.709 | 100% | 99,77% | |
| mới (04:58, có mặt nạ VN) | chỉ ô VN | 1.709 | 1.715 | 1.709 | **100%** | **99,65%** | **0%** |

Theo từng ngày (25 ngày có cảnh báo): tỉ lệ khớp theo batch thấp nhất 100%. 6 cảnh báo stream thừa là các ô bị chia đôi giữa 2 micro-batch
(một nửa quỹ đạo vượt ngưỡng dù cả quỹ đạo thì không). Lần mới: 389.396 bản ghi nhận đủ, độ trễ TB 4,9 s, p95 lớn nhất 10,8 s.
Số cảnh báo trước/sau mặt nạ: 6.824 → 1.717 dòng; phần bị bỏ là ô biển và nước láng giềng, vốn không có trong batch GĐ04–05.

![Chạy lại toàn bộ](../hinh/06-chay-lai-toan-bo.png)

- Hình chạy lại toàn bộ: thanh dài nhất là phân tích GĐ05 (598 s, 35% tổng); hai bước nhân bản cộng lại 441 s đứng thứ hai, dài hơn cả chuyển `s5p_co` (199 s).
  Các bước Spark nhỏ (chuyển FIRMS, thời tiết, CAMS, đếm dòng) đều ~30 s, phần lớn là khởi động YARN.

**So với kỳ vọng.**

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Chạy lại toàn bộ ~25–30 phút | 28,2 phút | Đạt | |
| Số dòng khớp tuyệt đối | 8/8 bảng khớp | Đạt | |
| Đưa .nc lên HDFS nhanh hơn nhờ 8 luồng | 65 s so với ~415 s một luồng hôm qua (6,4 lần) | Đạt | |
| Kiểm chéo ≥ 95% ô–quỹ đạo vượt ngưỡng trùng nhau | 99,96–100% theo batch, 99,65–99,77% theo stream | Đạt | |

**Bài học.** Bước nhân bản (`setrep -w 2`) tốn 441 s, 26% tổng thời gian: HDFS chép bù lần lượt hơn 750 file nhỏ.
Ghi thẳng với hệ số 2 ngay lúc Spark ghi (cấu hình khi tạo phiên) sẽ bỏ được bước này; chưa sửa vì không ảnh hưởng kết quả.
Lỗi lệch mặt nạ giữa stream và batch chỉ lộ ra khi nhìn app: nên kiểm chéo ngay khi thêm một nhánh xử lý mới.
