# Kịch bản thuyết trình và demo

File này do `pipeline/tools/tao_slide_bao_cao.py` sinh ra cùng lúc với slide `docs/bao-cao/Nhom7_Slide_BaoCao_BigData_CO.pptx`. Lời nói dưới đây cũng nằm trong phần ghi chú (Notes) của từng slide.
Sửa lời thì sửa trong script rồi chạy lại.

Giả định thời lượng: khoảng 20 phút nói + 6 phút demo (QD môn không ghi thời lượng; hỏi lại giảng viên nếu khác).

## 1. Lịch nói

| Slide | Tiêu đề | Người nói | Giây |
|---|---|---|---|
| 1 | Bìa | Hồ Sĩ Khải | 30 |
| 2 | Nội dung trình bày | Hồ Sĩ Khải | 25 |
| 3 | Bài toán, câu hỏi và mục tiêu | Hồ Sĩ Khải | 45 |
| 4 | Phân công công việc | Hồ Sĩ Khải | 35 |
| 5 | Dữ liệu thu thập được (01/2024–12/2025) | Hồ Sĩ Khải | 50 |
| 6 | Thu thập: cắt dữ liệu ngay tại nguồn | Hồ Sĩ Khải | 50 |
| 7 | Chất lượng dữ liệu: thô thật, phải tự lọc | Hồ Sĩ Khải | 50 |
| 8 | Vì sao đây là bài toán Big Data: 5V đo được | Hồ Sĩ Khải | 50 |
| 9 | Kiến trúc hệ thống đã triển khai | Cao Hải Đăng | 50 |
| 10 | Hạ tầng cụm: HDFS 4 DataNode + YARN + Spark | Cao Hải Đăng | 45 |
| 11 | Lưu trữ: chọn định dạng bằng số đo | Cao Hải Đăng | 45 |
| 12 | Phân vùng và nhân bản trên HDFS | Cao Hải Đăng | 45 |
| 13 | Tái lập: chạy lại cả pipeline bằng một lệnh | Cao Hải Đăng | 40 |
| 14 | Thay đổi so với đề xuất | Cao Hải Đăng | 45 |
| 15 | Xử lý batch: từ điểm ảnh tới bảng ô–ngày | Tống Văn Trọng | 50 |
| 16 | Hiệu năng Spark: cái tốn là số file ghi ra | Tống Văn Trọng | 45 |
| 17 | Kết quả: cột CO theo vùng và theo mùa | Tống Văn Trọng | 50 |
| 18 | CO và điểm cháy: tương quan có độ trễ | Tống Văn Trọng | 45 |
| 19 | K-Means: Việt Nam chia hai cụm Bắc – Nam | Tống Văn Trọng | 40 |
| 20 | Hồi quy GBT và ngưỡng P95: phát hiện trung thực | Tống Văn Trọng | 50 |
| 21 | Dự báo cột CO: chọn tầm bằng ACC ≥ 0,6, ra ngày mai | Tống Văn Trọng | 55 |
| 22 | Kết quả chính: trả lời ba câu hỏi | Tống Văn Trọng | 50 |
| 23 | Streaming gần thực: Kafka + Structured Streaming | Huỳnh Quang Sang | 50 |
| 24 | Streaming khi phát lại: độ trễ, thông lượng, kiểm chéo | Huỳnh Quang Sang | 50 |
| 25 | Dashboard: 9 màn, đọc thẳng kết quả Spark | Huỳnh Quang Sang | 40 |
| 26 | Hạn chế và hướng phát triển | Huỳnh Quang Sang | 45 |
| 27 | Đối chiếu tiêu chí môn và kết luận | Huỳnh Quang Sang | 40 |
| 28 | Demo chạy thật | Huỳnh Quang Sang | 20 |
| 29 | Cảm ơn, hỏi và đáp | Huỳnh Quang Sang | 15 |

| Người | Thời gian nói | Ghi chú |
|---|---|---|
| Tống Văn Trọng | 6 phút 25 giây |  |
| Hồ Sĩ Khải | 5 phút 35 giây |  |
| Cao Hải Đăng | 4 phút 30 giây |  |
| Huỳnh Quang Sang | 4 phút 20 giây | + demo ~6 phút 45 giây |
| **Tổng** | **20 phút 50 giây** | + demo |

## 2. Lời nói từng slide

**Slide 1 · Bìa** · Hồ Sĩ Khải · ~30 s

Em xin chào thầy và các bạn. Em là Hồ Sĩ Khải, đại diện nhóm 7 lớp 14DHTH05 báo cáo đồ án môn Thực hành Big Data: hệ thống Big Data giám sát khí CO và điểm cháy trên Việt Nam theo thời gian gần thực từ dữ liệu vệ tinh. Nhóm gồm Hồ Sĩ Khải, Tống Văn Trọng, Cao Hải Đăng và Huỳnh Quang Sang. Mỗi bạn trình bày liền một lượt phần mình đã làm, cuối buổi là demo chạy thật.

**Slide 2 · Nội dung trình bày** · Hồ Sĩ Khải · ~25 s

Bài trình bày đi theo phần việc của từng người, mỗi người nói một lượt. Em trình bày bài toán và dữ liệu. Đăng trình bày kiến trúc, lưu trữ phân tán và cách chạy lại cả hệ thống. Trọng trình bày xử lý batch, kết quả phân tích và học máy. Sang trình bày luồng gần thực, dashboard, tổng kết và demo. Cuối cùng là phần hỏi đáp.

**Slide 3 · Bài toán, câu hỏi và mục tiêu** · Hồ Sĩ Khải · ~45 s

CO sinh ra khi đốt cháy không hoàn toàn: giao thông, công nghiệp, đốt sinh khối, cháy rừng. Trạm mặt đất chỉ đo tại điểm, còn vệ tinh Sentinel-5P đo cột CO phủ cả nước mỗi ngày. Nhóm đặt ba câu hỏi: CO thay đổi theo vùng và mùa ra sao, điểm cháy liên hệ thế nào với CO tăng, và có cảnh báo được ô CO cao gần thời gian thực không. Phạm vi là khung Việt Nam, hai năm 2024–2025, lưới ô 0,1 độ. Bên phải là năm mục tiêu kỹ thuật.

**Slide 4 · Phân công công việc** · Hồ Sĩ Khải · ~35 s

Phân công giữ đúng như slide đề xuất, và thứ tự trình bày hôm nay đi theo đúng phần việc. Em phụ trách thu thập và kiểm tra dữ liệu. Đăng phụ trách hạ tầng HDFS, YARN, Spark, lưu trữ và tích hợp chạy cả pipeline. Trọng phụ trách Spark SQL, phân tích và học máy. Sang phụ trách Kafka, Structured Streaming và dashboard. Mỗi giai đoạn đều có nhật ký ghi người làm, số đo và quyết định.

**Slide 5 · Dữ liệu thu thập được (01/2024–12/2025)** · Hồ Sĩ Khải · ~50 s

Phần đầu tiên là dữ liệu. Nhóm thu thập bốn nguồn cho 731 ngày. Nguồn chính là Sentinel-5P: tải được 1.045 trên 1.050 quỹ đạo bay qua Việt Nam, 5 quỹ đạo thiếu chỉ chạm mép khung nên không có điểm ảnh; sau khi cắt chỉ còn 488 MB nhưng có gần 8 triệu điểm ảnh có giá trị CO. FIRMS có 241.457 điểm cháy. Open-Meteo cho thời tiết theo giờ tại 137 điểm lưới và CO mô hình CAMS chỉ để đối chiếu xu hướng. Ranh giới GADM dùng làm mặt nạ đất liền và vẽ bản đồ.

**Slide 6 · Thu thập: cắt dữ liệu ngay tại nguồn** · Hồ Sĩ Khải · ~50 s

Mỗi file Sentinel-5P là cả một vòng quỹ đạo toàn cầu, khoảng 226 MB, trong khi phần Việt Nam rất nhỏ. Nhóm thử ba cách trên cùng ba quỹ đạo: cắt khung giữ mọi biến được 1,43 MB, cắt khung và chỉ lấy khoảng 11 biến cần dùng còn 0,30 MB, tải nguyên file là 226 MB. Cả ba cho đúng cùng số điểm ảnh. Nhóm chọn cách B, nhỏ hơn tải nguyên file khoảng 750 lần. Script tải theo tháng, 4 luồng song song; job nào kẹt quá 4 phút thì huỷ và lấy lẻ phần thiếu. 24 tháng tải trong 4.612 giây.

**Slide 7 · Chất lượng dữ liệu: thô thật, phải tự lọc** · Hồ Sĩ Khải · ~50 s

Dữ liệu là mức L2: giá trị CO của từng điểm ảnh, từng lần quét, chưa gộp, chưa làm sạch. Trong khung Việt Nam hai năm có 14,15 triệu điểm ảnh, chỉ 56,4 phần trăm có giá trị CO vì mây che, và 46,1 phần trăm dùng được với cờ chất lượng qa lớn hơn 0,5. Cờ qa thực tế chỉ có bốn mức như hình: 0; 0,4; 0,7 và 1,0. Mức 0,7 chiếm gần ba phần tư, nên ngưỡng 0,5 giữ 81,6 phần trăm, còn nâng lên 0,7 thì chỉ còn 7,9 phần trăm, không đủ phủ. Nhóm giữ ngưỡng 0,5 như ESA khuyên.

**Slide 8 · Vì sao đây là bài toán Big Data: 5V đo được** · Hồ Sĩ Khải · ~50 s

Năm chữ V với số đo thật. Volume: nếu tải nguyên file thì khoảng 115 GB mỗi năm; cắt tại nguồn còn 488 MB cho hai năm, chính việc cắt này là một bước xử lý dữ liệu lớn. Velocity: NASA phát file gần thực sau 43 đến 51 phút, hệ thống xử lý tới 14.941 bản ghi mỗi giây. Variety: ba định dạng NetCDF, CSV, JSON, khác độ phân giải. Veracity: chỉ 46,1 phần trăm điểm ảnh dùng được. Value: cảnh báo từng ô CO cao, bản đồ theo mùa, so sánh vùng. Tiếp theo, bạn Đăng trình bày kiến trúc và phần lưu trữ phân tán.

**Slide 9 · Kiến trúc hệ thống đã triển khai** · Cao Hải Đăng · ~50 s

Em là Đăng. Đây là kiến trúc đã chạy thật, hai nhánh như đề xuất. Nhánh batch: Harmony cắt khung Việt Nam và 11 biến, Spark chuyển NetCDF sang Parquet nén zstd trên HDFS, rồi Spark trên YARN chạy SQL, K-Means, GBT và tính ngưỡng P95. Thay cho Airflow, nhóm viết một script chạy cả pipeline bằng một lệnh và tự đếm lại số dòng. Nhánh streaming: producer hỏi NASA mỗi 10 phút, tải file Sentinel-5P gần thực mới và gửi vào Kafka, Spark Structured Streaming lọc, gán ô, so ngưỡng và ghi cảnh báo; chế độ phát lại tháng 3/2025 giữ làm dự phòng. Kết quả hai nhánh đều lên dashboard.

**Slide 10 · Hạ tầng cụm: HDFS 4 DataNode + YARN + Spark** · Cao Hải Đăng · ~45 s

Cụm chạy trong WSL Ubuntu, giống bài thực hành tuần 2: một NameNode, một SecondaryNameNode, bốn DataNode, YARN với ResourceManager và NodeManager, Spark 3.5.1 chạy trên YARN. Ảnh bên trái là lệnh kiểm tra chụp hôm 17/12: đủ 4 DataNode sống, YARN đang chạy 3 container. Lúc đầu mỗi daemon Java tự lấy heap theo một phần tư RAM, khi job chạy chỉ còn 986 MB; nhóm giới hạn heap từng daemon, còn 2.590 MB, không phải sửa cấu hình Windows. Đặt sẵn jar Spark trên HDFS rút thời gian nộp job từ 32,3 xuống 24,3 giây.

**Slide 11 · Lưu trữ: chọn định dạng bằng số đo** · Cao Hải Đăng · ~45 s

Nhóm ghi cùng bảng CO năm 2024, hơn 4 triệu dòng, ra bảy định dạng và chạy ba truy vấn, mỗi truy vấn ba lần. CSV tốn 480 MB, Parquet nén zstd chỉ 92 MB, nhỏ hơn 5,2 lần và nhỏ hơn cả CSV gzip. Truy vấn chỉ cần hai cột trên Parquet nhanh hơn CSV gzip 10,7 lần, vì Parquet lưu theo cột, chỉ đọc cột cần. Zstd ghi nhanh nhất, 3,3 giây, nên nhóm chốt Parquet zstd cho mọi bảng sạch.

**Slide 12 · Phân vùng và nhân bản trên HDFS** · Cao Hải Đăng · ~45 s

Bảng chính s5p_co phân vùng theo ngày như đề xuất: 729 thư mục, lọc một ngày chỉ 0,22 giây. Cái giá là quét toàn bộ hai năm chậm hơn theo tháng 4,3 lần vì nhiều file nhỏ, nhưng vẫn chỉ 2,47 giây, nên nhóm giữ theo ngày cho bảng chính và theo tháng cho bảng dẫn xuất. Về nhân bản: với hệ số 1, tắt DataNode dn2 thì không đọc được bảng; hệ số 2 thì vẫn đọc được. Bảng sạch dùng hệ số 2, vùng raw hệ số 1 vì tải lại được.

**Slide 13 · Tái lập: chạy lại cả pipeline bằng một lệnh** · Cao Hải Đăng · ~40 s

Thay cho Airflow, nhóm viết chay_tat_ca.sh chạy từ dữ liệu thô tới bảng cho app: đưa lên HDFS, chuyển Parquet, nhân bản, tạo ô–ngày, phân tích, xuất cho app, rồi đếm lại số dòng tám bảng và so với lần chạy chuẩn. Lần chạy đủ mất 28,2 phút, cả tám bảng khớp tuyệt đối. Ảnh bên trái chụp hôm 17/12: bước kiểm tra đếm 27,8 triệu dòng, chữ KHOP ở mọi bảng. Bước lâu nhất là phân tích học máy, 10 phút; nhân bản đứng thứ hai vì HDFS chép bù hơn 750 file nhỏ.

**Slide 14 · Thay đổi so với đề xuất** · Cao Hải Đăng · ~45 s

Có sáu chỗ làm khác slide đề xuất, chỗ nào cũng có file quyết định ghi lý do và số đo. Giữ cột qa và lọc trong Spark để đổi ngưỡng không phải tải lại. Cắt thêm biến ở nguồn nên giữ được cả 24 tháng file gốc ở vùng raw. Nén zstd thay snappy. Hai chỗ đề xuất ghi là dự kiến: streaming có thêm chế độ phát lại bên cạnh dữ liệu gần thực thật, và điều phối bằng script thay Airflow để tiết kiệm RAM. Tiếp theo, bạn Trọng trình bày phần xử lý và kết quả phân tích.

**Slide 15 · Xử lý batch: từ điểm ảnh tới bảng ô–ngày** · Tống Văn Trọng · ~50 s

Em là Trọng, em trình bày phần xử lý batch và kết quả phân tích. Một job Spark đọc bảng s5p_co gần 8 triệu dòng, lọc qa lớn hơn 0,5 còn 6,5 triệu, gán mỗi điểm ảnh vào ô lưới 0,1 độ rồi gộp theo ô và ngày. Điểm cháy được đếm trong vùng 3 nhân 3 ô quanh mỗi ô, thời tiết lấy lúc 13 giờ Việt Nam, gần giờ vệ tinh bay qua. Kết quả là bảng o_ngay 3,3 triệu dòng. Nhóm kiểm tra bảo toàn: tổng số điểm ảnh trong bảng ô–ngày đúng bằng số dòng sau khi lọc, không mất dòng nào.

**Slide 16 · Hiệu năng Spark: cái tốn là số file ghi ra** · Tống Văn Trọng · ~45 s

Nhóm đo job tạo o_ngay với sáu cấu hình partition và bốn cấu hình executor. Bất ngờ lớn nhất: tắt AQE mà để mặc định 200 partition thì job mất 720 giây, gấp 8 lần khi bật AQE, vì mỗi task ghi file cho cả 24 tháng, tạo khoảng 4.800 file nhỏ. Bật AQE thì Spark tự gộp partition. Về executor, 2 executor nhanh nhất, 56,9 giây; executor thứ ba lại chậm hơn vì tranh RAM và CPU với chín tiến trình HDFS, YARN trên cùng máy. Mỗi cấu hình đo một lần nên chênh dưới 25 phần trăm chưa đủ kết luận.

**Slide 17 · Kết quả: cột CO theo vùng và theo mùa** · Tống Văn Trọng · ~50 s

Bản đồ hai mùa cho thấy mùa khô cả nửa phía Bắc và vùng giáp Lào đậm màu, mùa mưa nhạt gần như đều. Bản đồ có đánh dấu quần đảo Hoàng Sa và Trường Sa của Việt Nam. Theo bảng, vùng nào cũng có mùa khô cao hơn mùa mưa từ 1,44 đến 1,63 lần; Hà Nội cao nhất cả hai mùa, Đồng bằng sông Cửu Long thấp nhất. Đỉnh rơi vào tháng 3–4, tháng 4/2024 Hà Nội lên 0,07 mol trên mét vuông.

**Slide 18 · CO và điểm cháy: tương quan có độ trễ** · Tống Văn Trọng · ~45 s

Nhóm lấy độ lệch CO của mỗi ô–ngày so với trung bình cùng ô cùng tháng, rồi tính tương quan Pearson với số điểm cháy trong 3 nhân 3 ô quanh, cùng ngày và trễ một, hai ngày. Hệ số đều dương nhưng nhỏ. Mạnh nhất là Tây Bắc mùa khô với trễ hai ngày, 0,219: khói cần một đến hai ngày để làm cột CO quanh đó tăng rõ. Mùa mưa gần như bằng không, đúng với cơ chế đốt sinh khối mùa khô.

**Slide 19 · K-Means: Việt Nam chia hai cụm Bắc – Nam** · Tống Văn Trọng · ~40 s

Mỗi ô đất liền là một vector 12 giá trị CO theo tháng cộng mật độ điểm cháy, chuẩn hoá rồi chạy K-Means với k từ 2 đến 8. Silhouette cao nhất ở k bằng 2, 0,717; Bisecting K-Means cũng cho 0,717. Bản đồ chia đôi đất nước quanh vĩ tuyến 16: cụm phía Bắc lên đỉnh 0,059 tháng 3, cao hơn cụm phía Nam khoảng 40 phần trăm; tháng 7–8 hai cụm gần nhau.

**Slide 20 · Hồi quy GBT và ngưỡng P95: phát hiện trung thực** · Tống Văn Trọng · ~50 s

Mô hình GBT ước lượng CO ô–ngày, huấn luyện năm 2024, kiểm tra cả năm 2025, so với hai mốc. GBT chỉ giảm sai số 1,3 phần trăm so với mốc khí hậu ô–tháng; đặc trưng quan trọng nhất chính là khí hậu ô–tháng, 0,57, còn các đặc trưng điểm cháy đều dưới 0,015. Ngưỡng P95 cũng vậy: ô–ngày vượt ngưỡng có cháy gần 48,1 phần trăm so với 43,1 phần trăm ở ô thường. Nhóm không chỉnh số mà trình bày đây là phát hiện: mùa và vị trí giải thích phần lớn cột CO, điểm cháy tại chỗ chỉ giải thích phần nhỏ; có thể do khói từ ngoài khung như Lào, Myanmar, chưa kiểm chứng.

**Slide 21 · Dự báo cột CO: chọn tầm bằng ACC ≥ 0,6, ra ngày mai** · Tống Văn Trọng · ~55 s

Mô hình GĐ05 chỉ ước lượng CO cùng ngày nên chưa dự báo được. Nhóm làm thêm dự báo từng ô: mỗi tầm một mô hình HistGradientBoosting, chỉ dùng thứ đã biết hôm nay, train 2024, test cả năm 2025. Dự báo bao nhiêu ngày thì nhóm không đặt tay: trước khi chạy, nhóm đặt tiêu chí là một tầm chỉ được giữ nếu tương quan độ lệch ACC từ 0,6 trở lên, mốc ECMWF dùng cho tầm dự báo còn kỹ năng, và chắc chắn hơn mốc tốt nhất, tức cận dưới khoảng tin cậy 95 phần trăm của skill score lớn hơn 0. Thử từ 1 tới 7 ngày: ngày mai ACC 0,65, skill score 0,25; sang ngày thứ hai ACC chỉ còn 0,50, dưới ngưỡng; từ ngày thứ năm mô hình thua cả khí hậu. Nên hệ thống chỉ dự báo ngày mai. Dự báo chạy lại sau mỗi lượt bay thật.

**Slide 22 · Kết quả chính: trả lời ba câu hỏi** · Tống Văn Trọng · ~50 s

Tóm lại phần phân tích, đây là câu trả lời ngắn cho ba câu hỏi ban đầu. Một: cột CO mùa khô cao hơn mùa mưa 1,49 lần trên cả nước, Hà Nội cao nhất với 0,058 mol trên mét vuông. Hai: điểm cháy có liên hệ dương nhưng yếu; mạnh nhất ở Tây Bắc mùa khô với độ trễ hai ngày, hệ số 0,219. Ba: cảnh báo gần thực làm được trên dữ liệu thật của NASA; NASA mất khoảng 45 phút để phát file, hệ thống chỉ thêm khoảng 40 giây, và khi phát lại tháng 3 năm 2025 rồi tính lại bằng batch thì khớp 100 phần trăm. Phần luồng gần thực này bạn Sang trình bày ngay sau đây.

**Slide 23 · Streaming gần thực: Kafka + Structured Streaming** · Huỳnh Quang Sang · ~50 s

Em là Sang, em trình bày nhánh streaming. Producer cứ 10 phút hỏi NASA, thấy file Sentinel-5P gần thực mới thì tải về, tách từng điểm ảnh trong khung Việt Nam thành một bản ghi JSON và gửi vào Kafka; lúc bật thì nạp bù ba ngày gần nhất. Spark Structured Streaming chạy trên YARN đọc topic, mỗi micro-batch lọc qa, gán ô 0,1 độ, gộp theo quỹ đạo và ô, so với ngưỡng P95 cùng ô cùng tháng từ batch, chỉ cảnh báo ô có ít nhất một nửa là đất liền Việt Nam. Lượt bay ngày 16 và 17/12, NASA mất 43 đến 51 phút để phát file, hệ thống chỉ thêm khoảng 40 giây. Lượt 18/12 nhận trực tiếp: NASA tới sau 14 giờ 44 mới cho tìm thấy file và máy chủ tải lỗi ba lần, nên tổng trễ hơn hai giờ, nhưng phần của hệ thống vẫn chỉ 51 giây. Tháng 12 năm nay khoảng 30 phần trăm ô vượt ngưỡng; nhóm đã so bản gần thực với bản OFFL cùng quỹ đạo, khớp 0,999, nên đây là CO năm nay cao hơn chứ không phải lỗi nguồn.

**Slide 24 · Streaming khi phát lại: độ trễ, thông lượng, kiểm chéo** · Huỳnh Quang Sang · ~50 s

Để đo thông lượng và kiểm độ đúng, nhóm dùng chế độ phát lại. Ba cấu hình cùng phát lại 389.396 bản ghi, cả ba lần consumer nhận đủ, không mất bản ghi nào. Trigger 5 giây cho độ trễ trung bình 5,3 giây; trigger 30 giây thì 21 giây vì dữ liệu phải chờ cả chu kỳ. Đẩy producer lên tối đa được 14.941 bản ghi mỗi giây, Spark vẫn theo kịp với độ trễ 7 giây. Để chắc kết quả đúng, nhóm tính lại cảnh báo bằng batch trên cùng dữ liệu: 100 phần trăm cảnh báo batch có trong stream, 99,65 phần trăm cảnh báo stream được batch xác nhận; 6 cảnh báo thừa do một quỹ đạo bị chia sang hai micro-batch.

**Slide 25 · Dashboard: 9 màn, đọc thẳng kết quả Spark** · Huỳnh Quang Sang · ~40 s

Dashboard viết bằng Starlette và JavaScript thuần, đọc thẳng các bảng Parquet mà Spark xuất ra và file số đo. Có chín màn: tổng quan, bản đồ CO, xu hướng, CO và điểm cháy, phân tích và học máy, gần thời gian thực, dự báo ngày mai, hệ thống Big Data và nhật ký. Bên trái là bản đồ lưới 0,1 độ, có Hoàng Sa và Trường Sa. Bên phải là màn gần thời gian thực ở chế độ dữ liệu thật: giờ chụp của lượt bay gần nhất, bản đồ cột CO lượt bay đó, ô vượt ngưỡng viền đỏ, điểm cháy 24 giờ, độ trễ và giờ dự kiến của lượt kế tiếp. Nút ở góc chuyển sang chế độ phát lại.

**Slide 26 · Hạn chế và hướng phát triển** · Huỳnh Quang Sang · ~45 s

Về hạn chế: ngưỡng P95 tính từ 2024–2025 nên tháng 12/2026 có khoảng 30 phần trăm ô vượt; cụm chạy trên một máy nên bốn DataNode chủ yếu minh hoạ cơ chế; thí nghiệm hiệu năng mới đo một lần mỗi cấu hình; học máy khiêm tốn, dự báo chỉ đạt tiêu chí cho ngày mai; và mây che làm trung bình chỉ 44 phần trăm ô đất liền có dữ liệu mỗi ngày. Hướng phát triển gần nhất là ngưỡng cập nhật theo năm và đưa dữ liệu thật vào batch hằng ngày; tiếp theo là điểm cháy qua API, điểm cháy vùng rộng hơn và một mô hình riêng để báo trước ô vượt ngưỡng, cửa sổ theo thời gian quét và cụm nhiều máy thật.

**Slide 27 · Đối chiếu tiêu chí môn và kết luận** · Huỳnh Quang Sang · ~40 s

Em xin tổng kết bằng sáu tiêu chí chấm của môn. Mỗi tiêu chí đều có minh chứng chạy thật: HDFS bốn DataNode và Spark trên YARN cho lưu trữ, xử lý phân tán; Spark SQL, tương quan, K-Means, GBT, P95, Structured Streaming và dự báo ngày mai cho mô hình xử lý; bản đồ, biểu đồ và dashboard cho trực quan. Ba câu hỏi ban đầu đều có câu trả lời bằng số, toàn bộ chạy lại được bằng một lệnh, và mọi số trong báo cáo tra được về file số đo.

**Slide 28 · Demo chạy thật** · Huỳnh Quang Sang · ~20 s

Phần cuối là demo trên máy, em sẽ chạy theo năm bước trên slide. Nếu máy có sự cố, nhóm có ảnh chụp chạy thật hôm 17/12 làm dự phòng.

**Slide 29 · Cảm ơn, hỏi và đáp** · Huỳnh Quang Sang · ~15 s

Nhóm em xin cảm ơn thầy và các bạn đã lắng nghe. Nhóm sẵn sàng trả lời câu hỏi.

## 3. Demo (Sang điều khiển, Đăng hỗ trợ)

Lệnh lấy từ `docs/HUONG_DAN_DEMO.md`. Lệnh `bash` gõ trong cửa sổ Ubuntu đã `cd /mnt/f/HK1_Nam04/TH_BigData`.

| Bước | Thời lượng | Làm gì, nói gì |
|---|---|---|
| Trước buổi (Đăng, 15 phút trước giờ) | — | Đóng ứng dụng nặng. PowerShell: `wsl -d Ubuntu-22.04`, rồi `cd /mnt/f/HK1_Nam04/TH_BigData` và `bash pipeline/infra/demo_stream.sh bat_that` (~2,5 phút: bật HDFS, YARN, Kafka, consumer, producer dữ liệu thật; nạp bù 3 ngày chạy nền thêm 3–4 phút). Mở sẵn http://localhost:9870 và http://localhost:8088. Cửa sổ PowerShell khác: `powershell -ExecutionPolicy Bypass -File .\app\chay.ps1` (mở http://127.0.0.1:8765). |
| 1. HDFS | 45 s | Mở http://localhost:9870 → tab Datanodes: 4 nút In service. Utilities → Browse the file system → `/co_vetinh/s5p_co`: 729 thư mục `date=…`. Nói: dữ liệu lưu phân tán, bảng sạch nhân bản 2. |
| 2. Luồng dữ liệu thật | 30 s | Ubuntu: `bash pipeline/infra/demo_stream.sh trang_thai`: chế độ `nrt`, lần hỏi NASA gần nhất, lượt bay thật gần nhất (giờ chụp, số điểm ảnh, cảnh báo), lượt kế tiếp dự kiến. Nói: producer cứ 10 phút hỏi NASA, file mới thì tải và gửi Kafka. |
| 3. YARN | 20 s | Mở http://localhost:8088: ứng dụng `co_vetinh_stream_canh_bao` RUNNING. |
| 4. Dashboard, Gần thời gian thực → Dữ liệu thật | 90 s | http://127.0.0.1:8765 → Gần thời gian thực, nút **Dữ liệu thật** ở góc phải. Chỉ: giờ chụp của lượt bay gần nhất (giờ VN), bản đồ cột CO lượt bay đó, viền đỏ là ô đất liền vượt P95, chấm vàng là điểm cháy FIRMS 24 giờ; bảng cảnh báo; trễ NASA ~45 phút và trễ xử lý ~40 giây; dòng "Lượt kế tiếp (ước tính)". Đổi ô "Lượt bay" sang ngày trước. Nói rõ: tháng 12 năm nay ~30% ô vượt ngưỡng 2024–2025, bản gần thực khớp bản OFFL nên không phải lỗi nguồn. |
| 5. Dự báo ngày mai | 30 s | Dashboard → Dự báo. Chỉ: ngày mốc và giờ chạy (tự chạy lại sau mỗi lượt bay thật), bản đồ ô dự báo vượt P95 của ngày mai; khối **Vì sao 1 ngày**: ACC theo tầm 1–7 ngày, chỉ ngày mai trên vạch 0,6 (0,65; +2 ngày 0,50). Biểu đồ vùng: đường đo thật nối sang ngày dự báo. Bảng Dự báo so với thực tế: dự báo phát hôm trước so với lượt bay đã đo. |
| 6. Spark UI | 45 s | Link in ở dòng cuối `bat_that` (không dùng localhost:4040) → tab Structured Streaming: các micro-batch khi lượt bay vào (vài chục nghìn bản ghi một lúc), thời gian mỗi batch. |
| 7. Kết quả batch trên dashboard | 60 s | Màn Bản đồ CO (kéo thanh thời gian, bật Điểm cháy FIRMS; chỉ Hoàng Sa, Trường Sa; nút "Dữ liệu thật" xem các ngày gần thực), màn Phân tích & ML (cụm, hồi quy, P95). |
| 8. Phát lại (nếu còn thời gian) | 60 s | Ubuntu: `bash pipeline/infra/demo_stream.sh bat` (~35 s, tự dừng chế độ thật). Dashboard chọn **Phát lại**: độ trễ ~10 s, thông lượng, kiểm chéo 100% / 99,65%. Nói: giờ quét là của tháng 03/2025. |
| Sau buổi | 25 s | `bash pipeline/infra/demo_stream.sh tat` rồi `bash pipeline/infra/tat.sh`; Ctrl+C cửa sổ app. |

Tổng các bước trình diễn: khoảng 6 phút 45 giây.

### Phương án dự phòng

- Producer hoặc consumer chết (`trang_thai` báo `tắt`): `demo_stream.sh tat` rồi `bat_that` lại; xem `/tmp/co_vetinh_nrt_producer.log`, `/tmp/co_vetinh_demo_consumer.log`.
- Mất mạng hoặc NASA lỗi: dữ liệu thật đã nạp vẫn xem được trên dashboard; cần luồng chạy thì chuyển `bash pipeline/infra/demo_stream.sh bat` (phát lại, không cần mạng).
- Lượt bay của chính ngày demo có trên NASA khoảng 13:35–14:30; demo buổi sáng thì lượt mới nhất là của hôm trước, vẫn là dữ liệu thật.
- Dashboard báo "Demo streaming đang tắt" dù luồng chạy: đồng hồ WSL chạy nhanh hơn Windows vài chục giây; app đã cho phép lệch tới 120 s (sửa 17/12). Nếu vẫn báo tắt, bấm Làm mới; cảnh báo vẫn hiện trong bảng.
- Máy chậm, thiếu RAM: đóng trình duyệt nhiều tab; khi luồng chạy WSL chỉ còn ~0,4 GB trống (đo 17/12).
- Máy hỏng hẳn: mở ảnh chạy thật 17/12 trong `docs/hinh/minh-chung/`: `hdfs-datanode.png`, `hdfs-co-vetinh.png`, `yarn-ung-dung.png`, `spark-streaming-chi-tiet.png`, `app-streaming.png`, `cmd-01…04*.png`. App vẫn chạy không cần cụm (đọc `data/app/`), chỉ màn Gần thời gian thực không có lô mới.

## 4. Câu hỏi thầy có thể hỏi

Người trả lời: câu về dữ liệu, mô hình (Trọng, Khải); hạ tầng, lưu trữ (Đăng); luồng, dashboard (Sang).

**1. Dữ liệu này có phải đã được xử lý sẵn không?**

Là mức L2 của ESA/Copernicus: giá trị cột CO cho từng điểm ảnh, từng lần quét; mức dưới chỉ là phổ ánh sáng. Dữ liệu còn nguyên điểm thiếu, giá trị fill, cờ qa: trong 14.150.799 điểm ảnh trong khung chỉ 46,1% dùng được. Nhóm tự lọc, cắt khung, gộp lưới, ghép nguồn bằng Spark.

**2. Sao gọi là gần thực mà không phải thời gian thực?**

Vệ tinh bay qua Việt Nam mỗi ngày một lần, quanh 13:30. NASA phát file gần thực sau 42–51 phút theo dấu thời gian CMR (lượt 16–18/12). Hệ thống chỉ thêm 40–51 s từ lúc tải được file (tải ~30 s, Kafka, Spark), cộng tối đa 10 phút chờ lần hỏi kế tiếp. Lượt nhận trực tiếp 18/12 chậm hơn hai giờ vì NASA: tới sau 14:44 CMR mới trả về file, rồi máy chủ tải lỗi HTTP 502 ba vòng; phần hệ thống vẫn 51 s.

**3. Streaming đang chạy dữ liệu cũ à?**

Không, chế độ chính là dữ liệu thật (QD-011): producer hỏi NASA CMR mỗi 10 phút, tải file Sentinel-5P NRTI mới, lúc bật nạp bù 3 ngày. Chế độ phát lại 03/2025 (QD-009) giữ làm dự phòng và để đo thông lượng, kiểm chéo với batch (100% / 99,65%).

**4. Sao tháng 12 nhiều ô vượt ngưỡng vậy (~30%)?**

Ngưỡng P95 tính từ 2024–2025. Nhóm so cùng một quỹ đạo ngày 12/12 giữa bản gần thực và bản OFFL: khớp r = 0,999, lệch −0,09%, số ô vượt 277 so với 265. Vậy cột CO tháng 12/2026 cao hơn hai năm trước, không phải lỗi nguồn. Hướng sửa: ngưỡng cập nhật theo năm.

**5. qa_value là gì, sao chọn 0,5?**

Cờ chất lượng 0–1 của từng điểm ảnh (mây, điều kiện đo). Thực tế chỉ có 4 mức 0; 0,4; 0,7; 1,0. ESA khuyên dùng > 0,5; nâng lên 0,7 chỉ còn 7,9% dữ liệu (chỉ giữ mức 1,0), không đủ phủ.

**6. Sao GBT chỉ hơn mốc 1,3%?**

Khí hậu ô–tháng đã giải thích 50% (R² 0,500); đặc trưng tại chỗ (cháy, thời tiết) thêm rất ít. Giả thuyết: khói vận chuyển xa từ ngoài khung (Lào, Myanmar) chưa có trong đặc trưng. Nhóm báo đúng số, không chỉnh.

**7. Sao K-Means chỉ 2 cụm?**

Chọn theo silhouette trên k = 2…8: k = 2 cao nhất 0,717 (k = 3: 0,594; k = 4: 0,452). Dữ liệu chia Bắc–Nam rất rõ; tách nhỏ hơn thì cụm kém tách.

**8. Tương quan 0,2 có ý nghĩa không?**

Yếu nhưng dương và ổn định: Tây Bắc mùa khô n = 48.076 ô–ngày, tăng theo trễ 1–2 ngày; mùa mưa gần 0. Khớp cơ chế đốt sinh khối mùa khô.

**9. Sao không dùng MySQL hay MongoDB?**

Bài toán là quét và tổng hợp hàng triệu dòng, không cập nhật từng dòng. Parquet lưu theo cột trên HDFS: 92,1 MB so với CSV 480,1 MB, truy vấn 2 cột 0,55 s; Spark đọc trực tiếp, chia task song song.

**10. Sao không dùng Airflow như đề xuất?**

QD-010: dữ liệu lịch sử xử lý một lần, không có lịch chạy hằng ngày; Airflow thêm tiến trình nền khi WSL chỉ còn ~2,6 GB lúc Spark chạy. Script một lệnh 28,2 phút, tự đếm số dòng 8 bảng.

**11. 4 DataNode trên một máy có ý nghĩa gì?**

Minh hoạ cơ chế của HDFS: chia block, nhân bản, chịu lỗi. Thí nghiệm: hệ số 1 tắt dn2 thì "Could not obtain block", hệ số 2 vẫn đọc được. Không tăng tốc thật vì chung ổ đĩa, đã ghi ở phần hạn chế.

**12. Dữ liệu có đủ lớn để gọi là Big Data?**

Thô nếu tải nguyên file ~115 GB/năm (226 MB/quỹ đạo); cắt ở nguồn còn 488 MB/2 năm, cắt chính là một bước xử lý dữ liệu lớn. 8 bảng trên HDFS 27,8 triệu dòng; 3 định dạng; luồng tới 14.941 bản ghi/s; chỉ 46,1% điểm ảnh dùng được.

**13. Sao Spark chỉ nhanh hơn Python 1,4 lần?**

Dữ liệu cỡ vài trăm MB: Python một tiến trình xử lý chỉ 34,5 s nhưng mất 183 s đưa 729 thư mục lên HDFS. Spark ghi song song thẳng lên HDFS, lợi dần khi dữ liệu tăng (1 tháng thì Python còn nhanh hơn).

**14. Kết quả stream và batch có khớp nhau không?**

Kiểm chéo 03/2025: 1.709 cảnh báo batch đều có trong stream (100%); stream có 1.715, 6 thừa do một quỹ đạo bị chia sang 2 micro-batch (99,65%). Hướng sửa: cửa sổ theo thời gian quét + watermark.

**15. Sao chọn lưới 0,1°?**

Đo 3 mức trên 2 năm: 0,05° chỉ 1,01 điểm ảnh/ô, 98,7% ô chỉ 1 điểm; 0,1° có 1,98 điểm/ô, 25,9% ô 1 điểm; 0,25° chỉ 1.147 ô/ngày, quá thô (QD-005).

**16. Vì sao dự báo 1 ngày?**

Nhóm đặt tiêu chí trước khi chạy: một tầm chỉ giữ nếu ACC (tương quan giữa độ lệch dự báo và độ lệch thật so với khí hậu) từ 0,6 trở lên, mốc ECMWF dùng để đo tầm dự báo còn kỹ năng, và chắc chắn hơn mốc tốt nhất (cận dưới khoảng tin cậy 95% của skill score > 0, bootstrap theo ngày). Thử 1–7 ngày trên cả năm 2025: ngày mai ACC 0,65, SS 0,25 (0,21–0,29); +2 ngày ACC chỉ 0,50 vì độ lệch CO tắt nhanh (tự tương quan 0,64 sau 1 ngày, 0,49 sau 3 ngày); từ +5 ngày mô hình thua cả khí hậu. Nên chỉ dự báo ngày mai (QD-012, hình 10-tam-du-bao).

**17. Dự báo ngày mai tin được tới đâu?**

Trên test cả năm 2025, RMSE ngày mai 0,00492 mol/m², thấp hơn mốc tốt nhất 13,4%, ACC 0,65. Số test hơi lạc quan vì lúc test dùng thời tiết đo thay dự báo; bỏ hẳn thời tiết thì sai số ngày mai chỉ tăng 1,5%, nên phần lạc quan không quá mức đó. Mô hình kéo về mức trung bình nên báo trước ô vượt P95 rất kém (trúng 1,5–3,1%). Mọi dự báo phát ra đều được lưu; lần kiểm đầu: dự báo phát 12:38 cho 18/12 có RMSE 0,00427 trên 439 ô đo được, giữ CO gần nhất 0,00611; một ngày nên chỉ là một điểm kiểm tra (QD-012).

**18. Bản đồ có Hoàng Sa, Trường Sa không?**

Mọi bản đồ (hình báo cáo và dashboard) đều đánh dấu QĐ. Hoàng Sa, QĐ. Trường Sa (Việt Nam). Khung dữ liệu lon 102,1–109,5 chưa phủ tới hai quần đảo nên đánh dấu vị trí.
