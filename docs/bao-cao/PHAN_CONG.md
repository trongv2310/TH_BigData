# Phân công nhóm 4

Lớp 14DHTH05 · Giảng viên: Trương Trung Tín · Đề tài: Xây dựng hệ thống Big Data giám sát khí CO và điểm cháy trên lãnh thổ Việt Nam
theo thời gian gần thực từ dữ liệu vệ tinh.

Bảng 1 giữ nguyên phân công đã trình bày ở slide 5 của đề xuất. Các nhật ký giai đoạn đã ghi người làm theo bảng này.
Bảng 2 chia việc cho giai đoạn cuối (báo cáo, slide, demo). **Nhóm đọc lại và sửa cho đúng thực tế trước khi nộp**: tiêu chí 6 (1 điểm) chấm theo việc thật.

## 1. Phân công theo giai đoạn (giai đoạn 00–07)

| STT | MSSV | Họ tên | Phụ trách (slide 5 đề xuất) | Giai đoạn, sản phẩm chính | Tỉ lệ |
|---|---|---|---|---|---|
| 1 | 2001230365 | Hồ Sĩ Khải | Thu thập Sentinel-5P, FIRMS, Open-Meteo; chuẩn hóa và kiểm tra dữ liệu | GĐ02 thu thập 1.045 quỹ đạo S5P qua NASA Harmony, 241.457 điểm cháy FIRMS, 2,4 triệu dòng thời tiết, ranh giới GADM (`pipeline/thu_thap/`); thí nghiệm cắt A/B/C (QD-006); đếm độc lập 7.987.247 điểm ảnh để đối chiếu; GĐ03 phần chuyển NetCDF → Parquet | 25% |
| 2 | 2001230990 | Tống Văn Trọng | Spark SQL, phân tích không gian–thời gian, K-Means, hồi quy và ngưỡng cảnh báo | GĐ04 bảng `o_ngay` 3,3 triệu ô–ngày, tổng hợp vùng × tháng, thí nghiệm AQE và số executor (`jobs/xu_ly_o_ngay.py`); GĐ05 tương quan có trễ, K-Means, GBT, ngưỡng P95 (`jobs/phan_tich_05.py`); khảo sát dữ liệu ban đầu (`data_check/`) | 25% |
| 3 | 2001230174 | Cao Hải Đăng | Hạ tầng HDFS–YARN–Spark, Airflow và tích hợp hệ thống | GĐ01 cụm HDFS 4 DataNode + YARN + Spark trong WSL, giới hạn heap (QD-001, QD-007; `pipeline/infra/`); GĐ03 lưu trữ Parquet, thí nghiệm định dạng, phân vùng, nhân bản (QD-008); tích hợp: chạy cả pipeline bằng một lệnh `chay_tat_ca.sh` thay Airflow (QD-010) | 25% |
| 4 | 2001230757 | Huỳnh Quang Sang | Kafka, Structured Streaming, API, bản đồ và dashboard | GĐ06 producer phát lại, consumer Structured Streaming so ngưỡng P95, thí nghiệm trigger, kiểm chéo với batch (`pipeline/stream/`, QD-009); GĐ07 dashboard 8 màn Starlette + JavaScript, 11 test API (`app/`) | 25% |

Việc chung của cả nhóm: GĐ00 kế hoạch và quy ước số đo (`docs/KE_HOACH.md`, QD-002), nghiệm thu chéo (`docs/qa/BAO_CAO_QA.md`).

## 2. Giai đoạn cuối: báo cáo, slide, demo

Bản Word và slide đã được dựng bằng script (`pipeline/tools/tao_bao_cao_word.py`, `pipeline/tools/tao_slide_bao_cao.py`).
Việc còn lại của mỗi người là **đọc, sửa câu chữ, tập nói** phần của mình. Mỗi người nói liền một lượt theo thứ tự Khải → Đăng → Trọng → Sang; câu chuyển lượt đã có sẵn trong lời nói cuối mỗi lượt. Sửa số hay câu thì sửa trong script rồi chạy lại, đừng sửa tay trong file .docx/.pptx (lần dựng sau sẽ ghi đè).

| Người | Báo cáo Word (đọc, sửa) | Slide trình bày (nói) | Demo, nộp bài | Hạn |
|---|---|---|---|---|
| Tống Văn Trọng | Chương 1; mục 2.4 học máy; mục 3.4 xử lý batch; mục 4.1–4.3 kết quả phân tích; Chương 5; ghép bản cuối, cập nhật mục lục | slide 15–21 (lượt 3, ~5 phút 30): xử lý batch, hiệu năng Spark, kết quả phân tích, học máy, tóm tắt ba câu trả lời | trả lời câu hỏi về phân tích, mô hình | sáng thứ 6 18/12 |
| Hồ Sĩ Khải | mục 1.3 dữ liệu; mục 3.2 thu thập; mục 4.5 chất lượng dữ liệu; phụ lục B nguồn dữ liệu | slide 1–8 (lượt 1, ~5 phút 35): mở đầu, bài toán, phân công, nguồn dữ liệu, thu thập, chất lượng dữ liệu, 5V | mở đầu buổi bảo vệ; chuẩn bị máy chiếu; mở sẵn trang NASA CMR để trả lời "dữ liệu lấy ở đâu" | sáng thứ 6 18/12 |
| Cao Hải Đăng | mục 2.1–2.2 HDFS, YARN, Spark, Parquet; mục 3.1 kiến trúc; mục 3.3 lưu trữ; mục 4.4 hiệu năng; phụ lục A hướng dẫn chạy | slide 9–14 (lượt 2, ~4 phút 30): kiến trúc, hạ tầng cụm, lưu trữ, phân vùng và nhân bản, chạy lại toàn bộ, thay đổi so với đề xuất | bật cụm trước buổi bảo vệ (`bat.sh`), mở sẵn HDFS 9870, YARN 8088; đóng gói source nộp Classroom | chiều thứ 6 18/12 |
| Huỳnh Quang Sang | mục 2.3 Kafka, Structured Streaming; mục 3.5 streaming; mục 3.6 dashboard; mục 4.6 kết quả streaming | slide 22–28 (lượt 4, ~4 phút 20 + demo ~6 phút): streaming, số đo streaming, dashboard, hạn chế, đối chiếu tiêu chí và kết luận, demo, cảm ơn | điều khiển demo: `demo_stream.sh bat`, dashboard, Spark UI; có ảnh chụp dự phòng nếu máy lỗi | chiều thứ 6 18/12 |

Tập dượt chung: tối thứ 6 18/12 (buổi bảo vệ sáng hoặc chiều thứ 7 19/12), chạy đủ một lượt (nói + demo) trên đúng máy demo, bấm giờ, ghi lại chỗ quá giờ.

## 3. Nộp bài

| Tệp | Vị trí | Người chịu trách nhiệm |
|---|---|---|
| Báo cáo Word (+ PDF) | `docs/bao-cao/Nhom4_BaoCao_DoAn_BigData_CO.docx` | Trọng |
| Slide PPT (+ PDF) | `docs/bao-cao/Nhom4_Slide_BaoCao_BigData_CO.pptx` | Trọng |
| Source code (zip) | cách đóng gói ở `docs/bao-cao/HUONG_DAN_CHAY.md` mục 6 | Đăng |
| Demo | `docs/bao-cao/KICH_BAN_THUYET_TRINH.md` phần demo | Sang |
