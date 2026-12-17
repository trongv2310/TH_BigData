# NN · <Tên giai đoạn>

Người làm: · Bắt đầu: YYYY-MM-DD · Xong: YYYY-MM-DD · Kế hoạch: `docs/KE_HOACH.md` mục <số>

Viết phần (a) TRƯỚC khi chạy lệnh đầu tiên của giai đoạn. Các phần sau điền trong lúc làm và ngay sau khi xong.

## (a) Trước khi làm

**Chốt hướng gì.** Một đoạn ngắn: giai đoạn này sẽ làm ra cái gì, theo phương án nào.

**Các phương án đã so.**

| Phương án | Ưu | Nhược | Chọn? |
|---|---|---|---|

**Input → output dự kiến.** Nguồn, dung lượng, số bản ghi vào; định dạng, dung lượng, số bản ghi ra.

**Kỳ vọng và vì sao.** Con số cụ thể + căn cứ (số đã đo nào, phép tính nào). Ghi rõ "ước lượng".

**Sẽ đo gì, đo thế nào.** Tên chỉ số (khớp `chi_so` trong `metrics/so_do.jsonl`), công cụ đo, số lần lặp.

**Đạt khi.** Điều kiện kiểm tra được.

## (b) Đã làm gì

Theo thứ tự thời gian. Mỗi mục: thời điểm, lệnh (chép nguyên văn, một dòng), cấu hình đã đổi, kết quả ngắn.

| Thời điểm | Việc | Lệnh / cấu hình | Kết quả |
|---|---|---|---|

## (c) Số đo

Bảng số thật, chép từ `python pipeline/tools/ghi_so_do.py xem --giai-doan NN`. Ghi `lan_chay` để tra lại.

| Thí nghiệm | Phương án | Chỉ số | Giá trị | Đơn vị | Số lần đo |
|---|---|---|---|---|---|

## (d) Hình

Lưu trong `docs/hinh/NN-<ten>.png`, vẽ bằng `ghi_so_do.py ve` để hình luôn khớp số đo. Mỗi hình một dòng giải thích đọc hình thế nào.

![mô tả](../hinh/NN-ten.png)

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|

## (f) Bài học, việc tiếp

- Điều bất ngờ, lỗi đã gặp và cách sửa.
- Quyết định mới (nếu có, kèm file `docs/quyet-dinh/QD-NNN-*.md`).
- Việc tiếp theo; cập nhật `docs/STATUS.md`.
