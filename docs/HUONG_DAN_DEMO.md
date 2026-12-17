# Hướng dẫn chạy demo

Cho người mới. Lệnh `powershell` gõ trong PowerShell trên Windows. Lệnh `bash` gõ được theo một trong hai cách ở mục 0.
Thời gian ghi bên cạnh là số đo thật trên máy demo ngày 11/12/2026 (lần chạy của nhóm và lần nghiệm thu QA).

## 0. Trước khi bắt đầu

- Đóng bớt ứng dụng nặng trên Windows (trình duyệt nhiều tab, game…): cụm cần khoảng 5–6 GB RAM khi chạy Spark.
- Ổ F: nên còn trống ≥ 5 GB.

Hai cách gõ lệnh `bash`:

1. **Cửa sổ Ubuntu** (dễ theo dõi): gõ `wsl -d Ubuntu-22.04` trong PowerShell, rồi `cd /mnt/f/HK1_Nam04/TH_BigData`.
   Sau đó gõ các lệnh `bash ...` bên dưới như viết.
2. **Một dòng từ PowerShell** (không cần mở Ubuntu): bọc lệnh `bash ...` như sau, ví dụ bật demo streaming:

   ```powershell
   wsl -d Ubuntu-22.04 -- bash -c "cd /mnt/f/HK1_Nam04/TH_BigData && bash pipeline/infra/demo_stream.sh bat"
   ```

   Các tiến trình nền (HDFS, YARN, Kafka, consumer, producer) được tách khỏi phiên `wsl` nên vẫn chạy sau khi lệnh trả về.
   Đã thử 11/12: lệnh trả về sau 102 s (gồm bật cụm); 7 phút sau producer, consumer vẫn chạy, số cảnh báo tăng từ 67 lên 1.802.

## 1. Bật cụm HDFS + YARN (~1 phút; đo được 48–55 s)

```bash
bash pipeline/infra/bat.sh
```

Thấy `DataNode sống: 4` và `NodeManager RUNNING` là được. Xem trên trình duyệt: HDFS http://localhost:9870 , YARN http://localhost:8088 .

## 2. Chạy pipeline batch (tuỳ chọn, ~28 phút)

Dữ liệu và kết quả đã có sẵn trên HDFS và trong `data/app/`. Chỉ chạy lại khi muốn trình diễn cả luồng xử lý:

```bash
bash pipeline/chay_tat_ca.sh --bo-qua-tai                        # đủ bộ, dùng dữ liệu thô đã tải (~28 phút)
bash pipeline/chay_tat_ca.sh --bo-qua-tai --giai-doan 04,app,kt  # bản ngắn để trình diễn (~5–6 phút)
```

Mỗi bước in thời gian. Có giai đoạn `kt` thì cuối cùng in bảng đếm số dòng 8 bảng, chữ `KHOP` nếu trùng lần chạy chuẩn.

- Bản đủ bộ, lần đo 11/12: 28,2 phút. Đưa dữ liệu lên HDFS 1,5 phút, chuyển Parquet ~5 phút, nhân bản ~7 phút,
  bảng ô–ngày 1,5 phút, phân tích GĐ05 10 phút, xuất cho app 1,5 phút.
- Bản ngắn `04,app,kt`, QA đo 11/12: 5,6 phút (338 s) khi cụm đã bật sẵn. Gồm tạo bảng ô–ngày `o_ngay` ~2 phút,
  nhân bản `o_ngay` lên 2 bản ~1 phút, xuất cho app ~1,7 phút, đếm số dòng ~0,5 phút.

> **Cảnh báo về số đo.** Chỉ lần chạy đủ bộ (có đủ 03, 04, 05, app, kt) mới ghi thời gian vào `metrics/so_do.jsonl`.
> Chạy một phần (như bản ngắn) thì script **không** ghi, số đo tạm để ở `/tmp/co_vetinh_chay_tat_ca/so_do_khong_ghi.jsonl`.
> Lý do: app và báo cáo đọc thẳng file số đo; một lần chạy ngắn sẽ làm màn Hệ thống hiện "5,6 phút" thay cho số 28,2 phút của lần đủ bộ.
> Muốn ghi lần chạy một phần (ví dụ để đo riêng một giai đoạn), thêm `--ghi-so-do`.

Trong lúc chạy, mở YARN http://localhost:8088 để thấy job Spark và số executor.

## 3. Bật demo streaming (~35 giây khi cụm đã bật; ~1,7 phút nếu chưa bật, vì `bat` bật luôn HDFS, YARN, Kafka)

```bash
bash pipeline/infra/demo_stream.sh bat          # bật Kafka, consumer Spark, producer phát lại dữ liệu 03/2025
bash pipeline/infra/demo_stream.sh trang_thai   # xem số cảnh báo và 3 cảnh báo mới nhất
```

Cảnh báo ghi thêm vào `data/app/stream/canh_bao.jsonl` mỗi 10 giây (cảnh báo đầu tiên sau khoảng 1 phút).
Producer phát lại 1.000 bản ghi/giây, hết tháng 03/2025 trong ~6,5 phút rồi lặp lại. Chỉ ô có ≥ 50% đất liền VN mới được cảnh báo.
Sau khi khởi producer, script chờ 3 giây rồi kiểm producer và consumer; một trong hai đã dừng thì in 5 dòng log cuối, báo `Demo KHÔNG chạy` và thoát mã 1.

Spark UI của luồng: **http://localhost:8088/proxy/<application_id>/** (dòng cuối của `bat` in sẵn link đầy đủ).
Lấy `application_id` (dạng `application_1796942915549_0001`) bằng một trong hai cách:
mở YARN http://localhost:8088, tìm dòng tên `co_vetinh_stream_canh_bao`; hoặc gõ `yarn application -list` trong Ubuntu.
Không dùng `localhost:4040`: trang đó chuyển tiếp sang tên máy trong WSL (`...localdomain:8088`) mà Windows không phân giải được.
Đây là chế độ phát lại: dữ liệu cũ được gửi lại như thể vừa về; khi chạy thật, cảnh báo sẽ đến sau lúc vệ tinh chụp khoảng 1 giờ (NASA xử lý mất ~0,9 giờ).

## 4. Mở app dashboard (vài giây)

Trong PowerShell, tại thư mục đồ án:

```powershell
powershell -ExecutionPolicy Bypass -File .\app\chay.ps1
```

Mở http://127.0.0.1:8765 (QA đo: app lên sau 2,8 s). Màn "Gần thời gian thực" tự đọc cảnh báo mới mỗi 10 giây. Tắt app: Ctrl+C trong cửa sổ PowerShell đó.

## 5. Tắt hết (~25 giây)

```bash
bash pipeline/infra/demo_stream.sh tat   # dừng producer, consumer, Kafka
bash pipeline/infra/tat.sh               # dừng YARN, HDFS
```

Hoặc một dòng từ PowerShell:
`wsl -d Ubuntu-22.04 -- bash -c "cd /mnt/f/HK1_Nam04/TH_BigData && bash pipeline/infra/demo_stream.sh tat && bash pipeline/infra/tat.sh"`.
QA đo: dừng streaming 2,2 s, `tat.sh` 23,0 s.

Dữ liệu trên HDFS vẫn còn; lần sau chỉ cần bật lại từ bước 1.

## Lỗi hay gặp

| Triệu chứng | Nguyên nhân | Cách xử lý |
|---|---|---|
| `bat.sh` báo "HDFS chưa ra khỏi safe mode" | NameNode khởi động chậm khi máy bận | chờ 1 phút rồi chạy lại `bat.sh` |
| Job Spark đứng mãi, log có `Retrying connect to server: 0.0.0.0:8032` | ResourceManager đã tắt (bật YARN không qua `bat.sh`, hoặc WSL bị tắt) | `bash pipeline/infra/bat.sh` (script bật YARN tách khỏi phiên nên không bị tắt theo) |
| Lỗi `No module named 'pyarrow'` trong executor | nộp job bằng `spark-submit` trực tiếp | luôn nộp qua `bash pipeline/infra/spark_nop.sh <job.py>` |
| `demo_stream.sh bat` báo consumer chưa lên | thiếu RAM hoặc Kafka chưa sẵn | xem `/tmp/co_vetinh_demo_consumer.log`; tắt ứng dụng khác, chạy `demo_stream.sh tat` rồi `bat` lại |
| Máy chậm hẳn, ổ F: tụt nhanh | Windows nới `pagefile.sys` khi thiếu RAM | đóng ứng dụng khác; tắt cụm khi không dùng; khởi động lại máy sẽ thu nhỏ pagefile |
| Cổng 9870 / 8088 đã bị chiếm | đang bật Hadoop bản Windows (`F:\HK1_Nam04\BigData\hadoop-3.3.6`) | tắt Hadoop bản Windows; chỉ dùng bản trong WSL |
| `demo_stream.sh bat` báo `producer đã dừng` | Kafka chưa trả lời, hoặc thiếu thư viện Python trong WSL | đọc 5 dòng log in ra (đầy đủ ở `/tmp/co_vetinh_demo_producer.log`); `demo_stream.sh tat` rồi `bat` lại |
| Mở Spark UI ra trang lỗi `...localdomain` không tìm thấy | dùng link `localhost:4040` | dùng `http://localhost:8088/proxy/<application_id>/` (mục 3) |
| Màn Hệ thống của app hiện thời gian chạy lại ngắn bất thường | chạy `chay_tat_ca.sh` một phần kèm `--ghi-so-do` | lần đủ bộ mới là số chính; xoá dòng thừa phải hỏi nhóm trước, hoặc chạy lại đủ bộ |
| App không thấy cảnh báo mới | demo chưa bật hoặc consumer đã dừng | `demo_stream.sh trang_thai`; nếu "consumer: tắt" thì `tat` rồi `bat` lại |
| Tải lại dữ liệu (`chay_tat_ca.sh` không có `--bo-qua-tai`) báo 401/403 | token Earthdata hết hạn hoặc Harmony báo EULA giả | tạo token mới lưu vào `%USERPROFILE%\.earthdata_token`; lỗi 403 lẻ tẻ thì script tự thử lại |
