# Đang ở đâu

Cập nhật: 2026-12-18. Bảo vệ: thứ 7 19/12/2026.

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
| 09 | Dữ liệu thật: producer hỏi NASA CMR mỗi 10 phút, tải Sentinel-5P NRTI, nạp bù 3 ngày; FIRMS 24 giờ; consumer tách trễ NASA / trễ hệ thống, gom ô theo lượt bay; dashboard chọn Dữ liệu thật / Phát lại; lượt 16–17/12: trễ NASA 43–51 phút, trễ xử lý ~40 s, ~30% ô đất liền vượt P95; NRTI khớp OFFL (r = 0,999); lượt nhận trực tiếp 18/12: trễ hệ thống 132 phút do phía NASA (hệ thống 51 s); QD-011 | `09-du-lieu-that.md` |
| 10 | Dự báo cột CO (HistGradientBoosting, đọc bản xuất batch, train 2024 / test 2025). Tầm chọn bằng tiêu chí đặt trước (ACC ≥ 0,6 và cận dưới CI 95% của skill score > 0, bootstrap theo ngày), đánh giá 1–7 ngày: **N = 1** (ngày mai ACC 0,653, SS 0,250 [0,205; 0,290]; +2 ngày ACC 0,502). Chạy trên dữ liệu thật sau mỗi lượt bay (`pipeline/du_bao/`), màn dashboard "Dự báo" có khối "Vì sao 1 ngày"; QD-012 | `10-du-bao.md` |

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
- Demo streaming: `bash pipeline/infra/demo_stream.sh bat_that|bat|trang_thai|tat` (`bat_that` = dữ liệu thật NASA, `bat` = phát lại 03/2025, dự phòng).
- Tổng kết dữ liệu thật theo lượt bay: `python pipeline/tools/tong_ket_nrt.py [--ghi-so-do]`.
- Dự báo (PowerShell): huấn luyện, đánh giá 1–7 ngày và chọn tầm `py -3.13 pipeline/du_bao/huan_luyen.py` (~4 phút); hình căn cứ `python pipeline/tools/ve_ket_qua_10.py`; chạy trên dữ liệu thật `py -3.13 pipeline/du_bao/chay_nrt.py` (~8 s; `bat_that` tự gọi sau mỗi lượt bay).
- Xuất lại dữ liệu cho app: `bash pipeline/infra/spark_nop.sh pipeline/jobs/xuat_cho_app.py`.
- Trang tổng hợp (Windows): `python pipeline/tools/xuat_trang_tong_hop.py`.
- Trợ lý hỏi đáp trên dashboard (nút Hỏi, nút ? trên thẻ; Haiku/Sonnet qua Claude Code CLI): bật sẵn nếu máy có `claude-ext`; tắt bằng `$env:TRO_LY_LENH='tat'` trước khi chạy app (QD-013).

## Cần chú ý

- Ổ F: lúc 02:00 còn ~16 GB (pagefile đã co sau khi máy khởi động lại). Khi chạy Spark nặng, Windows có thể nới pagefile lên ~19 GB.
- Kết quả học máy khiêm tốn (GBT chỉ hơn mốc khí hậu 1,3%; ô vượt P95 có cháy gần 48% so với 43%): đã ghi trung thực, nên trình bày như phát hiện.
- Dự báo (GĐ10): chỉ dự báo ngày mai vì chỉ tầm này qua tiêu chí (câu trả lời mẫu ở QD-012). Ngưỡng ACC 0,6 là quy ước ECMWF, chưa trích được nguyên văn
  tài liệu gốc (trang ECMWF không tải được 18/12), khi trình bày nói "quy ước thông dụng". Thời tiết lúc huấn luyện là số đo nên số test lạc quan (~1,5% ở ngày mai);
  dự báo ô vượt P95 chỉ trúng 1,5–3,1% → bản đồ vượt ngưỡng của dự báo là tín hiệu tham khảo. Chạy cần Python 3.13 (có scikit-learn) trên máy demo.
- Streaming có hai chế độ (QD-011): dữ liệu thật (chính) và phát lại 03/2025 (dự phòng). Lượt bay qua VN mỗi ngày chụp khoảng 12:45–14:30, có trên NASA sau 45–60 phút;
  lượt 18/12 (quỹ đạo 47568) chụp 12:53 nhưng NASA tới sau 14:44 mới cho tìm thấy, tải được 15:48. Buổi bảo vệ 19/12: bật `bat_that` trước để nạp bù.
- Ngưỡng P95 tính từ 2024–2025; tháng 12/2026 có ~30% ô đất liền vượt (16–17/12). Không do lệch nguồn (NRTI khớp OFFL); khi trình bày nói rõ.
- Từ 11/12 05:00 consumer chỉ cảnh báo ô có ≥ 50% đất liền VN (trước đó 74,9% cảnh báo rơi ra biển, nước láng giềng); demo cũ chuyển vào `data/app/stream/cu/`.

## Việc tiếp theo

1. Lượt 18/12 (quỹ đạo 47568) đã nhận trực tiếp lúc 15:48 (mới 1 granule): trễ hệ thống 132 phút, gần hết là chờ phía NASA (CMR chưa trả về tới sau 14:44,
   GES DISC lỗi 502); phần của hệ thống 51 s. Dự báo phát 12:38 cho 18/12: RMSE 0,00427 trên 439 ô (giữ CO gần nhất 0,00611).
2. Buổi bảo vệ 19/12: bật `bat_that` (kèm dự báo tự động); sau ~14:00 lượt 19/12 về thì so được dự báo phát 18/12 cho 19/12.
