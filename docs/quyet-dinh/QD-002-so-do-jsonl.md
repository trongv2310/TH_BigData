# QD-002: Mọi số đo ghi vào một file JSONL chung

Ngày: 2026-12-10 · Giai đoạn: 00 · Trạng thái: chốt

## Chọn gì
Một file `metrics/so_do.jsonl`, mỗi dòng một bản ghi JSON: thoi_diem, lan_chay, giai_doan, thi_nghiem, phuong_an, chi_so, nhan, gia_tri, don_vi, ghi_chu.
Ghi và vẽ bằng `pipeline/tools/ghi_so_do.py`. Cần mở bằng Excel thì xuất CSV (`ghi_so_do.py xuat-csv`).

## So với gì
| Phương án | Ưu | Nhược |
|---|---|---|
| JSONL (chọn) | thêm dòng không phải đọc cả file; ghi chú có dấu phẩy vẫn an toàn; pandas, Spark, JS đều đọc được; ghi được từ WSL lẫn Windows chỉ bằng thư viện chuẩn | mở bằng Excel phải xuất CSV |
| CSV | mở thẳng bằng Excel | dễ hỏng khi ghi chú có dấu phẩy, xuống dòng; Excel hay đổi định dạng số |
| SQLite | truy vấn tốt | ghi đồng thời từ WSL qua `/mnt/f` dễ khoá file; khó xem nhanh |
| Mỗi giai đoạn một file | gọn từng phần | dashboard phải gom nhiều file |

## Vì sao
Dashboard ở giai đoạn sau đọc đúng một nguồn; nhật ký, báo cáo và dashboard luôn khớp số.
Thêm trường `nhan` (ngày, tháng, tên nguồn...) ngoài danh sách trường ban đầu để ghi được phân bố theo ngày/tháng mà không nhét vào `phuong_an`,
và trường `lan_chay` để biết số nào thuộc lần đo mới nhất khi chạy lại.

## Lệch đề xuất không
Không (đề xuất không nói cách lưu số đo).

## Khi nào xem lại
Nếu file vượt vài chục MB (rất khó xảy ra) hoặc cần nhiều người ghi cùng lúc từ nhiều máy.
