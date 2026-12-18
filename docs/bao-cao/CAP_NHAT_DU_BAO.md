# Cập nhật slide: dự báo ngày mai, có căn cứ chọn tầm (18/12 tối)

Tối 18/12 tầm dự báo được chọn lại bằng tiêu chí đặt trước (QD-012, nhật ký 10 mục a2): kết quả **chỉ dự báo ngày mai**.
Script `pipeline/tools/tao_slide_bao_cao.py` đã sửa theo. File `Nhom7_Slide_BaoCao_BigData_CO.pptx` đang mở trong PowerPoint lúc sửa nên **chưa dựng lại**.
Báo cáo Word và `KICH_BAN_THUYET_TRINH.md` đã dựng lại.

Cách nhanh nhất: đóng PowerPoint (lưu chỗ đã sửa tay vào script trước, vì dựng lại sẽ ghi đè), rồi chạy

```
python pipeline/tools/tao_slide_bao_cao.py --pdf
```

Nếu muốn sửa tay trong PowerPoint thì thay các chỗ dưới.

## Slide 21 (Trọng, ~55 s)

**Tiêu đề:** Dự báo cột CO: chọn tầm bằng ACC ≥ 0,6, ra ngày mai

**Nửa trái:** bỏ bảng RMSE 3 tầm, đặt hình `docs/hinh/10-tam-du-bao.png` (ACC theo tầm với vạch 0,6, skill score kèm CI 95%; nền xanh là tầm đạt).
Chú thích dưới hình: "Test 2025, 443.412 ô–ngày; nền xanh = tầm đạt cả hai tiêu chí."
Ba ô số dưới hình:

- **ACC 0,65**: ngày mai (CI 0,61–0,69); +2 ngày 0,50
- **SS 0,25**: so với mốc tốt nhất (CI 0,21–0,29)
- **1,5–3,1%** (màu cam): ô–ngày vượt P95 được dự báo trúng

**Nửa phải:** ảnh mới `docs/hinh/minh-chung/app-du-bao.png` (đã chụp lại, có khối "Vì sao 1 ngày"); chú thích "Dashboard → Dự báo, khối "Vì sao 1 ngày" (chụp 18/12/2026)."

**Dải cam dưới cùng:** Chạy thật mốc 18/12 (QD-012): dự báo 12:38 (trước lượt bay 12:53) cho 18/12: RMSE 0,00427 trên 439 ô, giữ CO gần nhất 0,00611.
Lần 20:24 (sau khi chọn tầm, chỉ ngày mai) cho 19/12: cả nước 0,0437, Hà Nội 0,0563 mol/m²; 959/2.787 ô vượt P95.

**Lời nói (Notes):**
Mô hình GĐ05 chỉ ước lượng CO cùng ngày nên chưa dự báo được. Nhóm làm thêm dự báo từng ô: mỗi tầm một mô hình HistGradientBoosting, chỉ dùng thứ đã biết hôm nay,
train 2024, test cả năm 2025. Dự báo bao nhiêu ngày thì nhóm không đặt tay: trước khi chạy, nhóm đặt tiêu chí là một tầm chỉ được giữ nếu tương quan độ lệch ACC
từ 0,6 trở lên, mốc ECMWF dùng cho tầm dự báo còn kỹ năng, và chắc chắn hơn mốc tốt nhất, tức cận dưới khoảng tin cậy 95 phần trăm của skill score lớn hơn 0.
Thử từ 1 tới 7 ngày: ngày mai ACC 0,65, skill score 0,25; sang ngày thứ hai ACC chỉ còn 0,50, dưới ngưỡng; từ ngày thứ năm mô hình thua cả khí hậu.
Nên hệ thống chỉ dự báo ngày mai. Dự báo chạy lại sau mỗi lượt bay thật.

## Các chỗ nhỏ ở slide khác

| Slide | Chỗ cũ | Thay bằng |
|---|---|---|
| Dashboard (lời nói) | "… gần thời gian thực, dự báo 1–3 ngày, …" | "… gần thời gian thực, dự báo ngày mai, …" |
| Hạn chế (gạch đầu dòng) | "Học máy khiêm tốn: GBT cùng ngày −1,3%; dự báo +3 ngày chỉ hơn mốc 2,2%" | "Học máy khiêm tốn: GBT cùng ngày −1,3%; dự báo chỉ đạt tiêu chí cho ngày mai (+2 ngày ACC 0,50)" |
| Hạn chế (lời nói) | "dự báo ba ngày chỉ hơn mốc 2,2 phần trăm" | "dự báo chỉ đạt tiêu chí cho ngày mai" |
| Đối chiếu tiêu chí (bảng, lời nói) | "dự báo 1–3 ngày" | "dự báo ngày mai" |
| Demo (ô Dashboard) | "Dự báo 1–3 ngày" | "Dự báo" |

## Hỏi đáp (đã có trong `KICH_BAN_THUYET_TRINH.md`, câu 16)

**Vì sao dự báo 1 ngày?** (câu ngắn để nói)

> Chúng em đặt tiêu chí trước khi chạy: một tầm chỉ giữ nếu ACC, tức tương quan giữa độ lệch dự báo và độ lệch thật so với khí hậu, từ 0,6 trở lên
> (mốc ECMWF dùng để đo tầm dự báo còn kỹ năng) và chắc chắn hơn mốc tốt nhất. Trên cả năm 2025, ngày mai ACC 0,65 và hơn mốc 25% MSE; sang +2 ngày
> ACC chỉ còn 0,50 vì độ lệch CO tắt nhanh, nên chỉ dự báo ngày mai.

Nếu bị hỏi tiếp:

- *Ngưỡng 0,6 lấy ở đâu?* Quy ước lâu năm của ECMWF: tầm mà ACC địa thế vị 500 hPa rơi xuống 60% (nay ECMWF dùng thêm mốc 80%). Đặt cho khí tượng, nhóm mượn cho cột CO.
- *+2 ngày vẫn hơn mốc mà?* Có, cận dưới SS 0,03 > 0, nhưng ACC 0,50: độ lệch dự báo chỉ khớp một nửa độ lệch thật, không đủ để đưa lên như một dự báo.
- *Sao không hạ ngưỡng xuống 0,5?* Chọn ngưỡng sau khi thấy số (0,502) là tự chọn cho đẹp; tiêu chí viết vào nhật ký trước lần chạy.
- *Vì sao CI bootstrap theo ngày?* Các ô cùng một ngày cùng chịu một kiểu thời tiết nên không độc lập; lấy mẫu lại theo ô sẽ cho khoảng tin cậy hẹp giả.
