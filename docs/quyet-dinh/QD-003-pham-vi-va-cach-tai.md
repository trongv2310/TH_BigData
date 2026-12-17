# QD-003: Dữ liệu lịch sử 01/2024–12/2025, khung VN, tải qua NASA Harmony

Ngày: 2026-12-10 · Giai đoạn: 02 · Trạng thái: chốt (xác nhận lại bằng thí nghiệm nhỏ A/B ở GĐ02)

## Chọn gì
- Thời gian: 01/01/2024 đến 31/12/2025 (731 ngày) cho nhánh batch; nhánh streaming lấy từ ngày bật producer.
- Không gian: khung lon 102,1–109,5, lat 8,2–23,4 như slide 6.
- Sentinel-5P CO bản OFFL (`C2087132178-GES_DISC`), tải qua NASA Harmony để chỉ nhận phần nằm trong khung.
- FIRMS: file năm theo nước VN của 3 nguồn VIIRS S-NPP, VIIRS NOAA-20, MODIS.

## So với gì
| Phương án tải S5P | Dung lượng 2 năm | Ghi chú |
|---|---|---|
| Harmony cắt khung (chọn) | ~4,9 GB (đã đo 4,73 MB/file × 1.050 file) | hay báo 403 EULA giả, phải thử lại |
| Tải nguyên file rồi tự cắt | ~240 GB (228 MB/file) | quá sức đĩa và mạng |
| OPeNDAP | nhỏ | chậm, khó cắt theo dải quét |

| Khoảng thời gian | Ưu | Nhược |
|---|---|---|
| 2 năm 2024–2025 (chọn) | đủ 2 mùa khô để so; chia train 2024 / test 2025 | |
| 1 năm | nhẹ | không chia train/test theo năm được |
| 2019–2026 (8 năm) | Volume lớn như slide 4 nêu | ~20 GB file đã cắt, quá chỗ đĩa và thời gian tải |

## Vì sao
Đã chốt lúc khảo sát 30/11/2026. Số liệu căn cứ ở `docs/KE_HOACH.md` mục 3.

## Lệch đề xuất không
Không. Slide 4 nêu ~115 GB/năm là dữ liệu thô toàn cầu để nói về Volume; slide 10 và 15 đã ghi cắt khung VN khi tải.

## Khi nào xem lại
Nếu tải 2 năm xong sớm và còn đĩa, có thể thêm 2026 (OFFL) để nối liền với luồng gần thực.
