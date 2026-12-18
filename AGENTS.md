# AGENTS.md

Đồ án môn Thực hành Big Data (Nhóm 7, 4 người, lớp 14DHTH05): hệ thống Big Data theo dõi khí CO trên Việt Nam từ vệ tinh Sentinel-5P TROPOMI,
ghép điểm cháy NASA FIRMS và thời tiết Open-Meteo. Hai nhánh: batch (HDFS + Parquet + Spark on YARN) và streaming gần thực (Kafka + Spark Structured Streaming).
Viết tài liệu, ghi chú, thông báo bằng tiếng Việt tự nhiên.

**Spec** là slide đề xuất `SlideDeXuat/Slide_DeXuat_DoAn_BigData_CO_VeTinh.pptx` (kể cả lời thuyết trình). Làm đúng đề xuất; lệch ở đâu thì ghi một file
`docs/quyet-dinh/QD-NNN-*.md` (mẫu `_MAU.md`). Kế hoạch và căn cứ số liệu: `docs/KE_HOACH.md`. Đang tới đâu: `docs/STATUS.md`.

## Thư mục

| Đường dẫn | Nội dung |
|---|---|
| `pipeline/` | code thu thập, xử lý dữ liệu và hạ tầng; `tools/` chứa công cụ chung |
| `app/` | dashboard xem bản đồ, kết quả phân tích và cảnh báo gần thực |
| `metrics/so_do.jsonl` | mọi số đo của đồ án, một nguồn cho nhật ký, báo cáo, dashboard; định dạng ở đầu `pipeline/tools/ghi_so_do.py` |
| `docs/nhat-ky/NN-*.md` | nhật ký từng giai đoạn theo `_MAU.md`; `docs/hinh/` hình; `docs/quyet-dinh/` quyết định |
| `data/raw/` | dữ liệu tải về (tạo ở GĐ02), không commit |
| `data_check/` | script và mẫu khảo sát 30/11/2026, chỉ đọc |

## Lệnh

```
python pipeline/tools/ghi_so_do.py xem --giai-doan 00          # xem số đo
python pipeline/tools/ghi_so_do.py ve --chi-so ... --ra docs/hinh/NN-ten.png
python pipeline/tools/kiem_ke_du_lieu.py --soi-diem-anh         # kiểm kê dữ liệu thô
bash pipeline/infra/demo_stream.sh bat_that|bat|trang_thai|tat   # (WSL) streaming: dữ liệu thật NASA / phát lại 03/2025
python pipeline/tools/tong_ket_nrt.py --ghi-so-do               # tổng kết, ghi số đo các lượt bay thật
py -3.13 pipeline/du_bao/huan_luyen.py                            # GĐ10: huấn luyện dự báo 1–3 ngày (cần scikit-learn, có ở Python 3.13)
py -3.13 pipeline/du_bao/chay_nrt.py                              # dự báo 3 ngày tới từ dữ liệu thật mới nhất (bat_that tự gọi)
$env:TRO_LY_LENH='tat'                                            # tắt trợ lý hỏi đáp trên dashboard trước khi chạy app (QD-013)
```

Python trên Windows (3.14) có h5py, pyarrow, pandas, matplotlib, cartopy; Python 3.13 (`py -3.13`) có scikit-learn cho GĐ10. Hadoop 3.3.6, PySpark 3.5.1, Kafka 4.1.2 chạy trong WSL `Ubuntu-22.04`
(đường dẫn dự án trong WSL: `/mnt/f/HK1_Nam04/TH_BigData`). Thư mục dự án trên HDFS: `/co_vetinh/`.

## Quy ước

- Mỗi giai đoạn: viết phần (a) của nhật ký (hướng chốt, phương án so sánh, kỳ vọng có số và căn cứ) trước lệnh đầu tiên; xong thì điền (b)–(f) và cập nhật `STATUS.md`.
- Số nào cũng là **đã đo** (có trong `metrics/`) hoặc **ước lượng** kèm căn cứ. Thí nghiệm so sánh đo cả phương án chọn lẫn ít nhất một đối chứng.
- Ghi số đo bằng `ghi_so_do.ghi(...)` hoặc `bam_gio(...)`; vẽ hình bằng `ghi_so_do.py ve` để hình khớp số.
- Gọi luồng là "gần thực" (trễ ~0,9 giờ), gọi đại lượng là "cột CO" đơn vị mol/m² (vệ tinh đo cả cột khí, không phải nồng độ mặt đất hay "chất lượng không khí").
- Bản đồ nào cũng thể hiện quần đảo Hoàng Sa và Trường Sa của Việt Nam.
- Khoá và tài khoản đọc từ biến môi trường hoặc file ngoài repo (`~/.earthdata_token`, `FIRMS_MAP_KEY`). Không in, không chép, không commit nội dung của chúng.
- Phần hạn chế trong báo cáo nhóm không nêu cấu hình phần cứng của riêng một máy; số đo môi trường để trong nhật ký.
- Tài nguyên đã có trên máy thì dùng lại; cần tải hay cài thứ mới thì hỏi chủ trước.

## Chỉ đọc, không sửa, không xoá

`SlideDeXuat/`, `data_check/`, file QD môn học, `Requirement.txt`, `docs/` cũ (bài tập tuần, PDF bài giảng), `ex1/`, `evidence/`, `setup/`, `tools/`, `ISO/`, `VirtualMachine/`,
`F:\HK1_Nam04\BigData\` (đồ án môn trước) và các thư mục HDFS ngoài `/co_vetinh/`. Git được quản lý ở thư mục gốc.
