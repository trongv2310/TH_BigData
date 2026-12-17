# Báo cáo QA nghiệm thu trước buổi demo

Ngày kiểm: 11/12/2026, bắt đầu 05:22. Người kiểm: thành viên mới, chỉ dựa vào `AGENTS.md`, `docs/STATUS.md`, `docs/HUONG_DAN_DEMO.md`, `docs/app.md`.
Công cụ: WSL `Ubuntu-22.04`, Playwright (Chromium) cho app, `metrics/so_do.jsonl` và nhật ký để đối chiếu số.
Không sửa code, dữ liệu hay tài liệu của người khác. Chỗ bắt buộc đụng tới dữ liệu chung ghi ở mục "Dấu vết còn lại".

## 1. Tóm tắt

| Mức | Số lỗi |
|---|---|
| Chặn demo | 0 nếu làm đúng từng chữ hướng dẫn; 1 có điều kiện (L1) |
| Nên sửa | 8 (L2–L9) |
| Nhỏ | 7 (L10–L16) |

Top rủi ro cho buổi demo:

1. **L1** Bật demo streaming bằng lệnh một dòng `wsl -- bash -c "... demo_stream.sh bat"` thì producer không chạy, mà script vẫn in "Demo đang chạy". App báo "Demo streaming đang tắt", không có cảnh báo mới. Chạy trong cửa sổ Ubuntu mở sẵn (đúng hướng dẫn) thì ổn.
2. **L2** Làm theo mục 2 của hướng dẫn (`--giai-doan 04,app`) ghi thêm 175 dòng vào `metrics/so_do.jsonl`. Màn Hệ thống đổi từ "28,2 phút" thành "5,6 phút" và lệch với nhật ký, `STATUS.md`, `app.md`.
3. **L3** Link Spark UI `http://localhost:4040` trong hướng dẫn không mở được trên Windows.
4. **L7** Cảnh báo "Mức vượt 0%" (cách xử lý ở mục 5).

Thời gian demo thật, từ máy tắt cụm tới tắt hết (đồng hồ treo tường):

| Bước | Thời gian đo | Hướng dẫn nói |
|---|---|---|
| 1. Bật cụm `bat.sh` | 53,6 s (HDFS 45,2 + YARN 7,0) | 48–55 s, khớp |
| 2. Pipeline `--bo-qua-tai --giai-doan 04,app,kt` | 338 s = 5,6 phút | ~3 phút (lệch, xem L5) |
| 3. Bật streaming `demo_stream.sh bat` | 35,2 s | 30–35 s, khớp |
| 4. Mở app `chay.ps1` | 2,8 s tới khi trả HTTP 200 | vài giây, khớp |
| 5. Tắt streaming | 2,2 s | |
| 5. Tắt cụm `tat.sh` | 23,0 s | ~15 s cho cả hai bước (lệch nhẹ) |

Tổng khoảng 8,5 phút nếu có chạy pipeline rút gọn, khoảng 2,5 phút nếu bỏ mục 2. Chạy đủ toàn bộ (28 phút) không làm lại, dùng số của nhật ký 06 (g).
Chi tiết bước 2: `o_ngay` 128,4 s (tạo 77,8 s + nhân bản 67,8 s), xuất cho app 102,2 s, đếm số dòng 33,5 s, bật cụm 4,7 s (đã bật sẵn). Kết quả đếm: `KIEM_TRA KHOP HET 27.839.319 dòng`, cả 8 bảng KHOP.
Ổ F: còn 16,3 GB sau khi xong (trước khi chạy 16,3 GB). WSL về trạng thái Stopped, `jps` chỉ còn chính nó.

## 2. Lỗi theo mức độ

### Chặn demo (có điều kiện)

**L1. Bật streaming từ lệnh một dòng làm producer chết.**
- Tái hiện: trong PowerShell chạy `wsl -d Ubuntu-22.04 -- bash -c "cd /mnt/f/HK1_Nam04/TH_BigData && bash pipeline/infra/demo_stream.sh bat"`, đợi nó thoát, rồi `... demo_stream.sh trang_thai`.
- Kỳ vọng: producer và consumer cùng chạy, cảnh báo mới sau ~1 phút.
- Thực tế: `producer: tắt`, không tồn tại `/tmp/co_vetinh_demo_producer.log`, consumer vẫn chạy. Script in "Demo đang chạy". Sau 4 phút app vẫn dừng ở lô 05:20 cũ và hiện "Demo streaming đang tắt". Khi tôi giữ phiên 8 s sau lệnh `bat` (`bat; sleep 8`) thì producer sống tiếp và app cập nhật bình thường. `docs/app.md` có ghi người làm app phải "giữ phiên Bash thêm 5 giây", nhưng `HUONG_DAN_DEMO.md` không nhắc.
- Ảnh: `docs/qa/QA-01-streaming-demo-tat-va-muc-vuot-0.png` (lúc producer chết).
- Gợi ý: `pipeline/infra/demo_stream.sh` (dòng `setsid nohup python3 ... producer` ở nhánh `bat`): thêm `sleep 3` rồi kiểm `pgrep` producer, không thấy thì in lỗi và `exit 1`. Hướng dẫn thêm một dòng: "bắt buộc chạy trong cửa sổ Ubuntu mở sẵn, đừng đóng".

### Nên sửa

**L2. Chạy một phần pipeline làm bẩn `metrics/so_do.jsonl`.**
- Tái hiện: làm mục 2 hướng dẫn, `bash pipeline/chay_tat_ca.sh --bo-qua-tai --giai-doan 04,app` (script ép `GHI_SO_DO=1`), rồi mở app màn Hệ thống.
- Kỳ vọng: số liệu chính thức (tổng 28,2 phút, 13 bước) không đổi.
- Thực tế: file tăng 175 dòng, thành "6.654 số đo". Thẻ "Chạy lại pipeline" hiện **5,6 phút**, "Bật cụm" thành trung bình 29,56 s (khoảng 4,71–54,41, 2 lượt). Nhật ký, `STATUS.md`, `app.md` vẫn viết 28,2 phút, nên app lệch với báo cáo ngay trước mặt thầy.
- Ảnh: `docs/qa/QA-03-he-thong-pipeline-5-6-phut.png`.
- Gợi ý: `pipeline/chay_tat_ca.sh` mặc định `GHI_SO_DO=0` khi `--giai-doan` không phải đủ bộ, hoặc cờ `--ghi-so-do`. Hướng dẫn cảnh báo "mục 2 sẽ ghi thêm số đo".

**L3. Spark UI `http://localhost:4040` không mở được.** Gõ link trong hướng dẫn thì máy chủ chuyển hướng (302) sang `http://DESKTOP-HHFANUM.localdomain:8088/proxy/...`, Windows không phân giải tên này. Cách dùng được, đã kiểm trả 200: `http://localhost:8088/proxy/<application_id>/` (lấy id ở YARN 8088). Gợi ý: sửa dòng này trong `HUONG_DAN_DEMO.md` mục 3, hoặc thêm tên máy vào `hosts`.

**L4. Chu kỳ tự cập nhật ghi sai.** Hướng dẫn mục 4 nói 15 giây. Đo thực tế: app gọi `/api/analysis/stream` lúc 05:35:26, :36, :46, tức 10 giây; `app/README.md` và `docs/app.md` cũng viết 10 giây. Sửa `HUONG_DAN_DEMO.md`.

**L5. Thời gian và kết quả của lệnh rút gọn viết lệch.**
- Hướng dẫn: `--giai-doan 04,app` "~3 phút", và mục 2 nói cuối cùng in bảng `KHOP`. Thực tế: 04 + app mất khoảng 5 phút (04 gồm cả bước nhân bản `o_ngay` 67,8 s, hướng dẫn không kể). Bảng `KHOP` chỉ in khi có giai đoạn `kt`, mà lệnh gợi ý không có `kt`.
- Gợi ý: đổi thành `--giai-doan 04,app,kt` và ghi "~5–6 phút".

**L6. Nhật ký 06 (e) và `docs/tong-hop.html` còn dòng cũ.**
- Dòng "Cảnh báo khớp khi chạy lại cùng file bằng batch: chưa kiểm, Chưa làm" còn trong `docs/nhat-ky/06-streaming.md` (e), trong khi mục (g) đã kiểm, kết quả 100% / 99,65%.
- `docs/tong-hop.html` (dựng 05:06) không có mục (g), không có 28,2 phút, 99,65%, 1.715. Tìm các chuỗi này trong HTML đều không thấy.
- Gợi ý: sửa dòng (e), chạy lại `python pipeline/tools/xuat_trang_tong_hop.py` sau khi nhật ký xong.

**L7. Cảnh báo "Mức vượt 0%".**
- Tái hiện: bật demo, mở màn Gần thời gian thực.
- Thực tế: trong 67 cảnh báo cũ, 4 dòng hiện 0% và 19 dòng dưới 1%. Trong 70 cảnh báo mới của lần demo này, 2 dòng 0% (1 dòng `co_tb` = `nguong` sau khi làm tròn 5 chữ số), 13 dòng ≤ 0,5%, 18 dòng (26%) dưới 1%. Nguyên nhân: consumer so `co_tb > nguong` trên giá trị chưa làm tròn (`pipeline/stream/consumer_canh_bao.py:76`), còn `vuot_pct` làm tròn 1 chữ số (`:79`) và `co_tb`, `nguong` làm tròn 5 chữ số khi ghi (`:98`). Người xem thấy "CO 0,04777 / P95 0,04777, vượt 0%" và hiểu là bug.
- Có nên chỉ cảnh báo khi vượt hẳn: **nên**, nhưng phải đổi cả hai phía. Lưu ý: kiểm chéo 100% / 99,65% đang dựa trên luật `>` giống nhau ở batch (`jobs/kiem_cheo_stream.py`) và stream. Nếu chỉ thêm biên ở stream thì số khớp tụt.
- Gợi ý theo thứ tự rủi ro tăng dần: (a) việc nhỏ nhất, chỉ ở app: hiện `< 0,1%` thay cho `0%`, ghi `vuot_pct` thêm 2 chữ số; (b) thêm công tắc "chỉ hiện vượt ≥ 1%" trong app, không đổi pipeline; (c) đổi luật thành `co_tb > nguong × 1,01` ở cả stream và batch, chạy lại `kiem_cheo_stream.py`, cập nhật 1.709/1.715 ở nhật ký 06 và `app.md`. Với hạn nộp tuần sau, tôi chọn (a)+(b).
- Ảnh: `QA-01-streaming-demo-tat-va-muc-vuot-0.png` (dòng Đắk Nông 0,04777 / 0,04777, 0%).

**L8. Hai hệ số r CO–điểm cháy trái chiều trên hai màn.**
- Màn CO & điểm cháy: Pearson theo chuỗi ngày cả nước r = 0,691 / 0,671 / 0,641 (giảm khi trễ tăng), Hà Nội −0,035, Tây Bắc 0,536 / 0,594 / 0,600.
- Màn Phân tích & ML (ô–ngày, độ lệch so với trung bình cùng ô cùng tháng): cả nước 0,071 / 0,093 / 0,099 (tăng khi trễ tăng), khớp nhật ký 05.
- Hai con số đều đúng theo định nghĩa riêng, nhưng thầy hỏi "r CO–điểm cháy là bao nhiêu" sẽ nghe hai đáp án. Chuỗi ngày chưa bỏ mùa vụ nên r cao một phần vì cả CO và điểm cháy cùng tăng mùa khô. Gợi ý: thêm một câu giải thích ở `app/web/science.js` hoặc phần "Cách ghép theo ngày" của màn điểm cháy, và nói rõ khi thuyết trình. Ảnh `QA-04-diem-chay-r-0-69-khac-r-0-07.png`.

**L9. Nhật ký thiếu đề mục theo mẫu `_MAU.md`.** Chi tiết ở mục 4: (c) của 00, 02, 04, 05, 06 không ghi `lan_chay`; chú thích hình thiếu ở 03 (7 hình, 2 dòng giải thích) và 06 (hình `06-chay-lai-toan-bo.png` không có dòng giải thích); (c) của 06 mô tả lần chạy trước mặt nạ đất liền VN (6.824 cảnh báo, 4,2%) mà không đánh dấu.

### Nhỏ

**L10.** App luôn mở ở nền tối, bỏ qua `prefers-color-scheme`; chỉ đổi qua nút ở góc phải (`localStorage co-theme`, `app/web/app.js:35`). Tôi đã dùng cách đặt `co-theme` để chụp nền sáng. Hướng dẫn demo không cần sửa nhưng nên biết.

**L11.** Định dạng số cắt số 0 cuối: R² mốc khí hậu hiện "0,5" (nên 0,500), GBT RMSE hiện "0,007" và MAE "0,0053" (nên 0,00700 và 0,00530). Làm bảng GBT so với mốc khó đọc: 0,00709 → 0,007. Ảnh mobile đã thấy ở màn Phân tích & ML.

**L12.** Nhật ký 05 (c): hồi quy tuyến tính RMSE 0,00707, R² 0,503; app đang hiển thị 0,00708 và R² 0,502 (bản xuất lại). Nhật ký 06 (g) đã ghi "9/61 chỉ số lệch nhẹ do lấy mẫu, kết luận không đổi", nhưng bảng ở nhật ký 05 chưa cập nhật. Cả hai giữ 1,3% khi làm tròn.

**L13.** Biểu đồ "Độ trễ theo lô" nối thẳng lô của hai lần demo khác nhau (04:59–05:20 và 05:34–05:38), nên đường đi qua khoảng trống 05:16 → 05:34. Cột "Giờ ghi cảnh báo" là giờ máy (2026) nên dễ tưởng cảnh báo hiện tại, trong khi giờ quét vệ tinh thật là 03/2025 (`gio_quet_utc`). Trạng thái "Đang nhận lô phát lại" có hiện, vẫn nên có thêm cột "Giờ quét".

**L14.** Nhãn tiến độ Tổng quan "7/9 giai đoạn đã hoàn tất" đúng với `STATUS.md`, nhưng GĐ07 ghi "Chưa ghi nhận" dù app chính là GĐ07. Chốt nhãn khi nộp.

**L15.** Hai độ trễ khác nhau trên hai màn: Tổng quan "Độ trễ TB phát lại · chu kỳ 5 giây: 5,3 giây", màn Gần thời gian thực 9,05 s (hoặc 6,5–9,6 s lúc chạy demo, trigger 10 s, 1.000 bản ghi/s). Cả hai đúng cấu hình, nhưng thầy sẽ thấy lệch. Thêm chú thích "demo dùng trigger 10 s".

**L16.** Nhật ký có "Người làm: agent (giao từ điều phối Orca, phần việc của …)" ở 00–06, hàng đầu 00 ghi "Ngày" thay "Bắt đầu". Khi nộp nên ghi tên thành viên thật.

## 3. App: đi qua tám màn

Kiểm bằng Playwright, desktop 1440×1000 và điện thoại 390×844, nền tối và sáng (bật bằng `localStorage co-theme`), tổng 32 lượt trang.

- **Console và mạng**: 0 lỗi console, 0 request 4xx/5xx khi chạy bình thường. Các `ERR_ABORTED` ở lượt đầu do chính script reload trang, không phải lỗi app. Khi tôi tắt máy chủ, trang streaming vẫn gọi `/api/analysis/stream` 10 giây một lần và ghi `ERR_CONNECTION_REFUSED` (đúng cơ chế, không báo gì trên giao diện).
- **Bố cục**: không có cuộn ngang ở cả 32 lượt (`scrollWidth = clientWidth`). Các bảng rộng hơn 390 px (Điểm cháy, Phân tích, Hệ thống, Nhật ký) nằm trong vùng cuộn riêng. Không thấy `NaN`, `undefined`, canvas hay SVG cao 0.
- **Hoàng Sa và Trường Sa** hiện trên Tổng quan, Bản đồ CO, bản đồ K-Means.
- **Bản đồ CO**: chọn ngày 15/03/2025 (7.837 ô có CO), ngày không hợp lệ (2023) bị từ chối, giữ giá trị cũ. Công tắc FIRMS hiện "1.145 điểm cháy"; chuyển Tháng hiện "11.248 ô có CO", "31.240 điểm cháy · gộp theo ô". Bấm ô hiện chuỗi thời gian (ví dụ "385 ngày có CO"). Thanh trượt, Phóng to, Đặt lại chạy đúng.
- **TP.HCM & xu hướng**: chuyển Tháng/Ngày đổi trục thời gian đúng, mùa khô TP.HCM 0,0404 và cả nước 0,043 khớp số đo.
- **CO & điểm cháy**: đổi vùng (5 vùng), độ trễ 0/1/2 ngày, mở cả ba mục "Cách ghép", "bảng Spark", "hình phân tích": không lỗi. Xem L8.
- **Phân tích & ML**: lọc vùng và mùa đổi số đúng, ví dụ Tây Bắc mùa khô 0,112 / 0,196 trên 48.076 ô–ngày (khớp nhật ký 05). Ngày P95 mặc định 31/12/2025 có "4 ô vượt ngưỡng".
- **Hệ thống Big Data**: 8 tab, lọc giai đoạn/thí nghiệm/chỉ số, phân trang tổng hợp và "Xem từng lần đo" đều chạy. GĐ07 và GĐ08 trong bộ lọc cho "Không có số đo trong bộ lọc" (hợp lý). Xem L2.
- **Nhật ký**: 7 nhật ký, 6 mục con của mỗi nhật ký, tab Quyết định (QD-001…008 và QD-app-01, đủ với `docs/quyet-dinh/`). Hình đều tải được. Bấm vào hình không mở hộp thoại phóng to (không có lỗi, chỉ không có tính năng này).
- **Gần thời gian thực khi demo chạy**: **có tự cập nhật**. Lúc 05:35:18 hiện lô 6, 14 cảnh báo, độ trễ TB 9,54 s; 32 giây sau hiện lô 9, 0 cảnh báo, 6,49 s, "Đang nhận lô phát lại", giờ cập nhật 05:35:41. Ba lần gọi API cách nhau đúng 10 giây. Chạy ổn định tới lô 26 (05:38:31). Ảnh `QA-02-streaming-chay-live-tu-cap-nhat.png`, `QA-05-streaming-mobile-live.png`.
- Lô 17–20: 0–17 cảnh báo/lô, xử lý lô 0,8–4,5 s, độ trễ TB 6,3–9,6 s. Thông lượng xử lý trên app dao động 2.229–6.947 bản ghi/s theo lô (producer chỉ gửi 1.000 bản ghi/s, nên con số này là tốc độ xử lý của lô, không phải mức tải).

## 4. Nhật ký GĐ00–06 theo mẫu (a) (c) (d) (e)

Phần (a) đủ cả 6 mục trong mẫu (chốt hướng, phương án, input → output, kỳ vọng và vì sao, sẽ đo gì, đạt khi) ở mọi giai đoạn 01–06. GĐ00 thiếu riêng mục "Input → output dự kiến" (đúng bản chất: GĐ00 chưa xử lý dữ liệu). Mọi hình trong `docs/hinh/` đều được tham chiếu, không link ảnh hỏng.

| GĐ | (a) chốt hướng, so sánh, kỳ vọng, lý do | (c) số đo thật | (d) hình | (e) so với kỳ vọng | Thiếu gì |
|---|---|---|---|---|---|
| 00 | Có (5 hàng so sánh) | Có, 5 thí nghiệm | 4 hình, có giải thích | 5 hàng | (c) không ghi `lan_chay`; đầu file ghi "Ngày" thay "Bắt đầu"; thiếu mục Input → output |
| 01 | Có (kỳ vọng RAM 2–3 GB, 17 số) | Có (có nhắc `so_do`) | 3 hình, 3 dòng giải thích | 6 hàng, 2 "Đạt một phần" | Đủ |
| 02 | Có (41 số trong kỳ vọng) | Có | 5 hình, 3 dòng giải thích | 8 hàng, 2 "Đạt một phần" | (c) không ghi `lan_chay` |
| 03 | Có | Có, ghi `lan_chay` | 7 hình, chỉ 2 dòng giải thích | 10 hàng, 3 hàng "Không/Một phần" có giải thích | Thiếu giải thích cho 5 hình |
| 04 | Có (55 số) | Có | 8 hình, 3 dòng giải thích | 10 hàng | (c) không ghi `lan_chay`; một số hình thiếu dòng đọc hình |
| 05 | Có | Có (RMSE LR lệch app, L12) | 8 hình, 3 dòng giải thích | 5 hàng, 3 "Không", đã giải thích trung thực | (c) không ghi `lan_chay`; chưa cập nhật số sau chạy lại |
| 06 | Có (25 số) | Có nhưng ngắn (3 cấu hình), (g) bổ sung nhiều | 3 hình + 1 hình ở (g), 2 dòng giải thích | 7 hàng, 1 hàng cũ "Chưa làm" (L6) | (c) là lần chạy trước mặt nạ VN, chưa đánh dấu; hình `06-chay-lai-toan-bo` thiếu giải thích |

Các kết quả "Không" đạt kỳ vọng (GBT 1,3% so với mục tiêu 10%, trễ 2 ngày không mạnh hơn trễ 0–1 ngày, ô vượt P95 có cháy gần 48% so với 43%) đều ghi trung thực kèm giải thích, khớp `STATUS.md`.

## 5. Số liệu: ~10 con số chính

Nguồn đối chiếu: M = `metrics/so_do.jsonl` (bản gốc, hash `90E10FB7…2B64`), N = nhật ký, T = `docs/tong-hop.html`, A = app (đọc trực tiếp từ giao diện).

| # | Số | M | N | T | A | Kết luận |
|---|---|---|---|---|---|---|
| 1 | Số dòng `s5p_co` | 7.987.247 | 7.987.247 (03, 06) | 7.987.247 | Tổng quan và Hệ thống 7.987.247 | Khớp. Chạy lại ra đúng số, KHOP |
| 2 | `o_ngay` | 3.297.596 | 3.297.596 (04, 06) | 3.297.596 | Tổng quan 3.297.596; Hệ thống 106,6 MiB, 3.297.596 dòng | Khớp |
| 3 | Dung lượng thô → Parquet | 488 MB → 180,2 MB | 488 → 180,2 (2,7 lần) | 488 MB | 488 → 180,2 MB | Khớp |
| 4 | Parquet so với CSV | CSV 480,13 MB, Parquet zstd 92,09 MB (năm 2024), tức 5,2 lần | 03: CSV 480,1 | T ghi kỳ vọng "3,0–3,3 lần", không ghi thực tế | App không hiện tỉ lệ | Không lệch (3,3 lần là ước tính GĐ00, 03 (e) đã giải thích). Nên đưa 5,2 lần vào báo cáo cho khỏi hiểu nhầm |
| 5 | CO mùa khô / mưa | 0,04299 / 0,02882 | 0,0430 / 0,0288, 1,49 | 1,49 lần | Phân tích "1,49 lần", Tổng quan "1,49×" | Khớp (0,04299 / 0,02882 = 1,492) |
| 6 | r CO – điểm cháy (ô–ngày) | M có (92 dòng tương quan) | 0,071 / 0,093 / 0,099, n = 896.628 | không có | Phân tích 0,071 / 0,093 / 0,099, 896.628 | Khớp; xem L8 về r = 0,691 ở màn Điểm cháy |
| 7 | k của K-Means | k_chon = 2, silhouette 0,7174 | k = 2 (0,717) | k = 2…8 | k = 2, 0,717 | Khớp. Lưu ý M có hai lần chạy, k ≥ 4 lệch nhẹ (nhật ký 06 (g) đã nêu) |
| 8 | GBT so với mốc khí hậu | RMSE giảm 1,3% | 1,3% (0,00709 → 0,00700) | 1,3% | 1,3% | Khớp; LR RMSE nhật ký 0,00707, app 0,00708 (L12) |
| 9 | Trễ streaming | 5 s: TB 5,3; chạy lại: 4,89 s | 5,3 s (c); 4,9 s (g) | 5,3 s | Tổng quan 5,3 s; màn streaming 9,05 s (trigger 10 s) | Nhất quán nhưng xem L15. `STATUS.md` ghi "4,9–5,3 s" |
| 10 | Khớp stream–batch | 100% / 99,65% (1.709 / 1.715) | 100% / 99,65% | không có (L6) | Streaming: 100%, 1.709/1.709 và 99,65%, 1.709/1.715 | Khớp (M còn cả số cũ 99,66% / 99,77% khi chưa lọc VN) |
| 11 | Ô–ngày vượt P95 | 29.489, 48,08% so với 43,15% | 29.489, 48,1% | 48,1% so với 43,1% | 29.489, 48,08%, 43,15% | Khớp |
| 12 | Tổng thời gian chạy lại | 28,2 phút (13 bước, lần chuẩn) | 28,2 phút | không có | Hệ thống hiện 5,6 phút khi M có thêm dòng từ lần chạy một phần | Lệch do L2 |
| 13 | Tổng số dòng đếm | 27.839.319, 8/8 KHOP | 27,8 triệu (`STATUS.md`) | | | Khớp |
| 14 | Số quỹ đạo | 1.045 / 1.050 | 1.045 / 1.050 | 1.045 / 1.050 (99,5%) | 1.045 | Khớp |

Số khác lệch trong tài liệu: L4 (15 giây hay 10 giây), L5 (~3 phút hay ~5 phút), L6 (T chưa có (g)), L12.

## 6. Việc nhỏ đã biết: cảnh báo "Mức vượt 0%"

Xem L7. Kết luận: nên sửa, nhưng sửa ở lớp hiển thị trước (hiện `< 0,1%`, thêm công tắc "vượt ≥ 1%"), vì đổi luật ở consumer buộc chạy lại kiểm chéo và cập nhật các số 1.709 / 1.715 / 99,65% trong nhật ký 06, `app.md`, app.

## 7. Dấu vết còn lại và cách tôi xử lý

- Làm mục 2 hướng dẫn tạo ra 175 dòng mới trong `metrics/so_do.jsonl`, sinh lại bảng xuất `data/app/` (cùng số dòng, 5 file khác vài byte do cách sắp xếp, các phần `o_ngay/` đổi tên part mới) và ghi thêm vào `data/app/stream/canh_bao.jsonl` (67 → 137 dòng) và `so_do_stream.jsonl`. HDFS `/co_vetinh/` được ghi lại cùng số dòng.
- Tôi đã khôi phục `metrics/so_do.jsonl` về bản gốc (hash trước = sau = `90E10FB793CF6E6C9100521D005AC7348241C3701D394E3B3C3126C6446C2B64`), khôi phục `canh_bao.jsonl` và `so_do_stream.jsonl` về bản trước kiểm. Bảng Parquet và JSON xuất lại trong `data/app/` để nguyên (cùng nội dung).
- Đã tắt streaming, YARN, HDFS, app. Không đọc file khoá, không in khoá. Đã xoá thư mục `.playwright-mcp` mà công cụ tạo ở thư mục gốc.
- Chỉ ghi vào `docs/qa/`: báo cáo này và 5 ảnh `QA-01…QA-05`.
