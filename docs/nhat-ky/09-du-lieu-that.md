# 09 · Dữ liệu thật gần thực (Sentinel-5P NRTI, FIRMS 24 giờ)

Người làm: Nhóm 4 · Bắt đầu: 2026-12-18 · Xong: 2026-12-18 · Kế hoạch: `docs/KE_HOACH.md` mục 9 (phần NRT), QD-009 mục "Khi nào xem lại"

## (a) Trước khi làm

Phần này viết lúc 00:50 ngày 18/12, sau hai lệnh thăm dò (hỏi CMR, tải thử một file NRTI) và trước khi viết code.

**Chốt hướng gì.** Thêm producer dữ liệu thật vào nhánh streaming đang có: cứ 10 phút hỏi NASA CMR tìm granule Sentinel-5P L2 CO bản NRTI
giao khung VN, tải file mới, gửi từng điểm ảnh vào cùng topic `co_vetinh_s5p`. Lúc bật thì nạp bù 3 ngày gần nhất để luôn có dữ liệu thật để xem.
Tải thêm điểm cháy FIRMS 24 giờ (file công khai). Consumer giữ logic GĐ06, thêm: trường nguồn, độ trễ thật (tách NASA và hệ thống),
gom ô theo lượt bay để dashboard vẽ bản đồ CO của lượt bay gần nhất. Dashboard thêm lựa chọn **Dữ liệu thật / Phát lại**.

**Các phương án đã so.**

| Việc | Phương án | Chọn? | Vì sao |
|---|---|---|---|
| Lấy file NRTI | Harmony cắt khung / tải nguyên file | tải nguyên file | Harmony `capabilities` của collection NRTI (C4392195769) trả `subsetting` = false |
| Lúc bật | chỉ chờ lượt bay mới / nạp bù N ngày | nạp bù 3 ngày | ngoài 13:30–14:30 vẫn có 2–3 lượt bay thật để xem |
| Gom ô cho bản đồ | trong consumer / job Spark định kỳ | trong consumer | không chạy hai ứng dụng Spark cùng lúc trên máy 16 GB |
| Điểm cháy | file 24 giờ công khai / API có khoá | file công khai | không tìm thấy `firms_key.txt` hay biến `FIRMS_MAP_KEY` trên máy |
| Đối chứng | — / so NRTI với OFFL cùng quỹ đạo | có | ngưỡng P95 tính từ OFFL; cần biết NRTI có lệch không |

**Input → output dự kiến.** CMR lúc 00:45: 17 granule NRTI qua VN từ 11/12 (9 quỹ đạo), 15–35 MB/file; 3 ngày gần nhất có 5 granule.
Mỗi lượt bay khoảng 20–30 nghìn điểm ảnh trong khung (GĐ00: 24.201 và 31.608 điểm/ngày NRT). Ra: cảnh báo, bảng ô theo lượt bay, độ trễ.

**Kỳ vọng và vì sao.**

- Trễ NASA (chụp → có trên CMR) 45–65 phút (ước lượng: QD-009 đo file NRT 16/12 có trên máy chủ sau 45–65 phút).
- Trễ xử lý (producer thấy file → cảnh báo) dưới 1 phút: tải ~30 MB (thử: 30 MB trong 34 s) + Kafka + một micro-batch 10 s (GĐ06: 5–15 s).
- Trễ hệ thống (có trên CMR → cảnh báo) dưới 12 phút: chờ chu kỳ hỏi tối đa 10 phút + trễ xử lý.
- Số ô vượt P95 khoảng 5% ô đất liền (đúng định nghĩa P95), tháng 12 có thể cao hơn nếu năm 2026 nhiều CO hơn 2024–2025.
- NRTI và OFFL cùng quỹ đạo lệch dưới 1% (cùng thuật toán, chỉ khác dữ liệu khí tượng đầu vào; ước lượng).
- Lệnh `bat_that` từ cụm tắt: ~2,5 phút (GĐ08: bật cụm ~80 s + consumer lên ~60 s).

**Sẽ đo gì, đo thế nào.** `metrics/so_do.jsonl` giai đoạn 09, ghi bằng `python pipeline/tools/tong_ket_nrt.py --ghi-so-do` (một lần mỗi lượt bay):
`so_granule`, `dung_luong_tai`, `thoi_gian_tai`, `so_diem_anh`, `so_diem_anh_qa`, `so_o`, `so_canh_bao`, `ti_le_o_vuot_p95`, `tre_nasa`, `tre_xu_ly`,
và với lượt nhận trực tiếp thêm `tre_he_thong`, `tre_tong`. Đối chứng `nrti_vs_offl` bằng `pipeline/tools/so_nrti_offl.py`. Thời gian lệnh bật/tắt (`lenh_demo`).

**Đạt khi.** `demo_stream.sh bat_that` bật được từ cụm tắt; dashboard hiện giờ chụp thật, bản đồ lượt bay, cảnh báo, điểm cháy 24 giờ, độ trễ, lượt kế tiếp;
chế độ phát lại vẫn chạy; test API pass; có số đo cho ít nhất 2 lượt bay thật.

## (b) Đã làm gì

| Thời điểm (18/12/2026) | Việc | Lệnh / cấu hình | Kết quả |
|---|---|---|---|
| 00:45 | Thăm dò CMR, Harmony | `short_name=S5P_L2__CO_____HiR_NRT`, `harmony.../capabilities?collectionId=C4392195769-GES_DISC` | 17 granule qua VN từ 11/12; Harmony không cắt được NRTI |
| 00:48 | Tải thử 1 file NRTI bằng token | GES DISC `data.gesdisc.earthdata.nasa.gov` | lần đầu HTTP 502, thử lại được 29,9 MB trong 33,7 s; đọc bằng `doc_mot_file` của GĐ03 chạy được |
| 00:50–00:55 | Viết code | `pipeline/stream/producer_nrt.py`; sửa `consumer_canh_bao.py` (trường nguồn, `o_luot.jsonl`, trễ thật), `producer_phat_lai.py` (thêm `"nguon": "phat_lai"`), `demo_stream.sh` (`bat_that`), `pipeline/tools/tong_ket_nrt.py` | |
| 00:55–00:57 | Bật chế độ thật từ cụm tắt | `bash pipeline/infra/demo_stream.sh bat_that` | 147,1 s (HDFS 48 s, YARN 11 s, Kafka 17 s, consumer Spark lên) |
| 00:57–01:01 | Nạp bù 3 ngày | producer tự chạy | 5 granule, 4 có điểm trong khung; 2 lượt bay 16/12 và 17/12; FIRMS 2.312 điểm |
| 01:03 | Sửa ước tính lượt kế tiếp | dùng toàn bộ lịch sử CMR (~7 ngày) thay vì 3 ngày, khởi động lại riêng producer | lượt kế tiếp: quỹ đạo 47568, chụp khoảng 12:49 ngày 18/12 |
| 01:05–01:30 | Dashboard | API `/api/stream/nrt`, `/api/stream/nrt/map`; màn Gần thời gian thực có chọn nguồn; Bản đồ CO thêm bước "Dữ liệu thật"; Tổng quan thêm thẻ dữ liệu thật | 12 test API pass; Playwright 36 ảnh, 9 màn, không lỗi |
| 01:15–01:25 | Đối chứng NRTI–OFFL | `python3 pipeline/tools/so_nrti_offl.py --ghi-so-do` (quỹ đạo 47483, 12/12) | OFFL 2026 nằm ở collection v3, Harmony cũng không cắt được, phải tải nguyên file ~220 MB; xem (c) |

Đường đi của một điểm ảnh thật: NASA CMR → `producer_nrt.py` (tải file vào `data/raw/s5p_nrt/`, đọc, gửi Kafka) → topic `co_vetinh_s5p` →
`consumer_canh_bao.py` trên YARN (lọc qa > 0,5, ô 0,1°, so P95 ô–tháng, chỉ ô ≥ 50% đất liền VN) → HDFS `/co_vetinh/stream/{s5p_nrt,canh_bao_nrt,nrt_o_luot}`,
topic `co_vetinh_canh_bao`, `data/app/stream/nrt/{canh_bao,o_luot,so_do_stream}.jsonl` → dashboard.

## (c) Số đo

Chép từ `python pipeline/tools/ghi_so_do.py xem --giai-doan 09`. Lần chạy: nạp bù 20261218-0106 (tổng kết), đối chứng 20261218-0117.

**Theo lượt bay** (thí nghiệm `du_lieu_that`, phương án `nap_bu`, mỗi lượt đo 1 lần):

| Lượt bay (giờ VN) | Granule | Tải | Điểm ảnh (qa > 0,5) | Ô | Cảnh báo | Ô đất liền vượt P95 | Trễ NASA | Trễ xử lý |
|---|---|---|---|---|---|---|---|---|
| 16/12 13:27, quỹ đạo 47540 | 2 | 41,9 MB · 41,6 s | 23.336 (21.703) | 8.692 | 702 | 30,4% | 50,5 phút | 42,8 s |
| 17/12 13:08, quỹ đạo 47554 | 2 | 51,4 MB · 53,0 s | 17.339 (14.951) | 7.670 | 722 | 31,4% | 42,6 phút | 39,4 s |

Trễ NASA theo từng granule: 42,1 / 58,9 phút (16/12), 41,9 / 43,3 phút (17/12); granule 15/12 (quỹ đạo 47526) giao khung VN theo CMR nhưng không có điểm nào trong khung chữ nhật.
Trễ hệ thống chưa có: cả hai lượt đều là nạp bù (file đã nằm trên NASA trước khi bật producer). Lượt nhận trực tiếp đầu tiên dự kiến là quỹ đạo 47568 ngày 18/12.

**Lượt nhận trực tiếp 18/12 (quỹ đạo 47568)** (phương án `truc_tiep`, `python pipeline/tools/tong_ket_nrt.py --ghi-so-do` lúc 15:53):

| Lượt bay (giờ VN) | Granule | Tải | Điểm ảnh (qa > 0,5) | Ô | Cảnh báo | Ô đất liền vượt P95 | Trễ NASA (theo dấu CMR) | Trễ xử lý | Trễ hệ thống | Trễ tổng |
|---|---|---|---|---|---|---|---|---|---|---|
| 18/12 12:53, quỹ đạo 47568 | 1 | 20,1 MB · 26,2 s | 2.743 (2.241) | 1.402 | 127 | 28,9% (trên 439 ô) | 41,7 phút | 51,0 s | 7.923,7 s (132 phút) | 174,7 phút |

Trễ hệ thống lần này không phản ánh tốc độ của hệ thống. Dấu thời gian CMR của granule là 13:36:41, nhưng lần hỏi CMR lúc 14:44 của producer (và lần kiểm tay lúc 14:45)
chưa thấy granule nào của quỹ đạo 47568; mới nhất là 47567, không qua Việt Nam. Khi CMR đã trả về, máy chủ tải GES DISC báo HTTP 502 ở 3 vòng hỏi liền (mỗi vòng
thử 6 lần, lỗi cuối 15:44); vòng 15:48 tải được, 51 giây sau có cảnh báo. Lượt này mới có 1 granule (phần VN chụp 12:53:05–12:54:59), ít điểm ảnh hơn hẳn hai lượt nạp bù
(17–23 nghìn); granule thứ hai của lượt chưa có trên CMR lúc 15:52. Vậy phần của hệ thống vẫn là ~50 giây; phần chờ là ở phía NASA (đánh chỉ mục CMR và lỗi máy chủ tải).

**Đối chứng NRTI và OFFL** (thí nghiệm `nrti_vs_offl`, quỹ đạo 47483 ngày 12/12, 6.638 ô có CO qa > 0,5 ở cả hai bản):

| Chỉ số | NRTI | OFFL |
|---|---|---|
| Cột CO trung bình (mol/m²) | 0,04074 | 0,04073 |
| Lệch trung vị NRTI so với OFFL | −0,09% | |
| Tương quan theo ô | r = 0,999 | |
| Ô ≥ 50% đất liền VN vượt P95 (trên 1.970 ô) | 277 (14,1%) | 265 (13,5%) |

**Khác:** FIRMS 24 giờ lúc 01:03: 2.312 điểm trong khung (NOAA-20 1.274, NOAA-21 850, S-NPP 0, MODIS 188). Lệnh `bat_that` từ cụm tắt 147,1 s.
Đồng hồ WSL so với máy chủ NASA (header `Date`): lệch dưới 1 s, nên trễ tính bằng giờ WSL trừ giờ CMR dùng được.

## (d) Hình

Ảnh dashboard chế độ dữ liệu thật: `docs/screenshots/app-streaming-that-{dark,light}-{desktop,mobile}.png`.
Thẻ trên cùng là lượt bay gần nhất (giờ chụp thật), bản đồ là cột CO của lượt bay đó, viền đỏ là ô đất liền vượt P95, chấm vàng là điểm cháy 24 giờ.

![Màn Gần thời gian thực, chế độ dữ liệu thật](../screenshots/app-streaming-that-dark-desktop.png)

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Trễ NASA 45–65 phút | 42,6 và 50,5 phút (granule 41,9–58,9) | Đạt | thấp hơn cận dưới chút ít: lần này đo từ lúc chụp xong phần VN tới khi CMR ghi nhận |
| Trễ xử lý < 1 phút | 39,4 và 42,8 s | Đạt | phần lớn là tải file (15–30 s/granule) |
| Trễ hệ thống < 12 phút | 132 phút (lượt 18/12, nhận trực tiếp); phần của hệ thống sau khi tải được: 51 s | Không | gần hết là chờ phía NASA: CMR chưa trả về granule lúc 14:44 dù dấu thời gian là 13:36, rồi GES DISC báo HTTP 502 ba vòng hỏi (xem (c)) |
| ~5% ô đất liền vượt P95 | 30,4% và 31,4% (16–17/12); 14% (12/12) | Không | không do nguồn: NRTI và OFFL cùng quỹ đạo khớp r = 0,999. Cột CO tháng 12/2026 cao hơn tháng 12 của 2024–2025 mà ngưỡng được tính |
| NRTI lệch OFFL < 1% | −0,09% | Đạt | |
| `bat_that` ~2,5 phút | 147,1 s | Đạt | |

## (f) Bài học, việc tiếp

- Máy chủ GES DISC thỉnh thoảng trả HTTP 502 trong vài phút. Producer không đánh dấu granule tải lỗi là đã gửi, vòng hỏi sau tải lại.
- Lệnh `pkill -f producer_nrt.py` trong `bash -c "..."` tự giết chính lệnh đó (dòng lệnh chứa chữ cần tìm); trong `demo_stream.sh` không gặp vì tên nằm trong file script.
- Bản OFFL từ năm 2026 nằm ở collection mới (v3, C4392195724) mà Harmony chưa cắt được; nếu cần tải thêm OFFL 2026 cho batch phải tải nguyên file (~220 MB/quỹ đạo).
- Tỉ lệ vượt ngưỡng cao là phát hiện, không phải lỗi; khi trình bày nói rõ ngưỡng tính từ 2024–2025.
- Trễ "NASA" tính theo dấu thời gian CMR có thể sai lệch lớn: lượt 18/12 có dấu 13:36 nhưng tới 14:44 tìm CMR chưa thấy. Muốn đo đúng phải ghi thêm
  lần hỏi đầu tiên thấy granule (hiện `phat_hien` bị ghi đè bằng lần tải được) và số vòng tải lỗi.
- Quyết định: QD-011 (thay một phần QD-009).
- Việc tiếp: để producer chạy qua 13:30–14:30 ngày 18/12 để có lượt bay nhận trực tiếp, rồi `python pipeline/tools/tong_ket_nrt.py --ghi-so-do` để ghi trễ hệ thống.
