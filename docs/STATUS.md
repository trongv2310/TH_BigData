# Đang ở đâu

Cập nhật: 2026-12-17. Bảo vệ: thứ 7 19/12/2026.

## Xong

| GĐ | Kết quả chính | Nhật ký |
|---|---|---|
| 00 | kế hoạch, kiểm kê, QD-001…005 | `docs/nhat-ky/00-…` |
| 01 | HDFS 4 DataNode + YARN + Spark 3.5.1 trong WSL; heap daemon giới hạn (QD-007) | `01-moi-truong.md` |
| 02 | S5P 1.045/1.050 quỹ đạo (488 MB, QD-006), FIRMS 241.457 điểm, thời tiết 137 điểm, CAMS 42 điểm | `02-thu-thap.md` |
| 03 | HDFS `/co_vetinh/`: `s5p_co` 7.987.247 dòng Parquet zstd theo ngày; thí nghiệm định dạng, phân vùng, nhân bản (QD-008) | `03-luu-tru.md` |
| 04 | `o_ngay` 3.297.596 ô–ngày; tổng hợp vùng × tháng; hiệu năng (AQE, executor) | `04-xu-ly-batch.md` |
| 05 | tương quan có trễ, K-Means (k = 2), GBT so với mốc, ngưỡng P95 ô–tháng | `05-phan-tich-hoc-may.md` |
| 06 | Kafka + Structured Streaming phát lại, cảnh báo (chỉ ô đất liền VN), độ trễ 4,9–5,3 s (trigger 5 s); demo một lệnh; kiểm chéo stream–batch khớp 100% / 99,65% | `06-streaming.md` |
| 07 | Dashboard `app/`: chạy bằng `app/chay.ps1` (http://127.0.0.1:8765), 8 màn, 11 test API + kiểm tra Playwright; đã sửa theo nghiệm thu QA | `docs/app.md` |
| 08 | Word 46 trang, slide 28 trang (+ PDF), kịch bản thuyết trình, hướng dẫn chạy, phân công; ảnh minh chứng chạy thật 17/12; QD-009, QD-010; sửa lỗi đồng hồ WSL trên dashboard | `08-bao-cao-va-demo.md` |

### Chạy lại toàn bộ (11/12, 04:26–04:54)

`bash pipeline/chay_tat_ca.sh --bo-qua-tai` (trong WSL): 28,2 phút từ bật cụm tới xuất cho app; 8 bảng (27,8 triệu dòng đếm) khớp tuyệt đối lần trước.
Bước lâu nhất: GĐ05 10 phút, nhân bản HDFS 7,4 phút, chuyển `s5p_co` 3,3 phút. Chi tiết: nhật ký 06 mục (g). Hướng dẫn demo cho người mới: `docs/HUONG_DAN_DEMO.md`.

Dữ liệu cho app: `data/app/` (28 mục, mô tả ở `docs/du-lieu-app.md`, danh mục máy đọc `data/app/danh_muc.json`).
Trang tổng hợp cho người xem: `docs/tong-hop.html`.

### Sửa theo nghiệm thu QA (11/12, `docs/qa/BAO_CAO_QA.md`)

- `demo_stream.sh bat` chạy được cả bằng lệnh `wsl ... bash -c "..."` một dòng từ PowerShell; kiểm producer, consumer sau 3 s, chết thì báo lỗi và thoát mã 1.
- `chay_tat_ca.sh` chạy một phần (`--giai-doan` thiếu giai đoạn) không ghi vào `metrics/so_do.jsonl` trừ khi thêm `--ghi-so-do`.
- Hướng dẫn demo: link Spark UI qua proxy YARN, chu kỳ app 10 s, bản ngắn `--giai-doan 04,app,kt` ~5–6 phút, tắt cụm ~25 s.
- Nhật ký: thêm `lan_chay`, dòng đọc hình; 05 theo số lần chạy lại (hình GĐ05 vẽ lại); 06 (e) đã kiểm chéo; Parquet zstd nhỏ hơn CSV 5,2 lần (3,3 lần chỉ là ước tính GĐ00).

## Đang chờ (việc của nhóm)

| Việc | Ở đâu |
|---|---|
| Mỗi người đọc, sửa phần của mình; xác nhận tỉ lệ đóng góp | `docs/bao-cao/PHAN_CONG.md` |
| Hỏi thầy thời lượng trình bày (kịch bản giả định 20 phút + 6 phút demo) | `docs/bao-cao/KICH_BAN_THUYET_TRINH.md` |
| Tập dượt tối thứ 6 18/12 trên máy demo; đóng gói source | `docs/bao-cao/HUONG_DAN_CHAY.md` mục 6 |

## Lệnh hay dùng (trong WSL, `cd /mnt/f/HK1_Nam04/TH_BigData`)

- Bật / tắt cụm: `bash pipeline/infra/bat.sh` / `bash pipeline/infra/tat.sh` (cụm đang **tắt**).
- Demo streaming: `bash pipeline/infra/demo_stream.sh bat|trang_thai|tat`.
- Xuất lại dữ liệu cho app: `bash pipeline/infra/spark_nop.sh pipeline/jobs/xuat_cho_app.py`.
- Trang tổng hợp (Windows): `python pipeline/tools/xuat_trang_tong_hop.py`.

## Cần chú ý

- Ổ F: lúc 02:00 còn ~16 GB (pagefile đã co sau khi máy khởi động lại). Khi chạy Spark nặng, Windows có thể nới pagefile lên ~19 GB.
- Kết quả học máy khiêm tốn (GBT chỉ hơn mốc khí hậu 1,3%; ô vượt P95 có cháy gần 48% so với 43%): đã ghi trung thực, nên trình bày như phát hiện.
- Producer streaming hiện chỉ phát lại file đã tải; chưa nối nguồn NRT thật (đã thống nhất bỏ qua).
- Từ 11/12 05:00 consumer chỉ cảnh báo ô có ≥ 50% đất liền VN (trước đó 74,9% cảnh báo rơi ra biển, nước láng giềng); demo cũ chuyển vào `data/app/stream/cu/`.

## Việc tiếp theo

1. Tuỳ chọn: nối file NRT thật vào producer (QD-009, mục "Khi nào xem lại").
