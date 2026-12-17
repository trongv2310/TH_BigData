# 08 · Báo cáo Word, slide báo cáo, hướng dẫn và phân công

Người làm: Nhóm 4 (soạn khung chung; mỗi thành viên duyệt phần mình theo `docs/bao-cao/PHAN_CONG.md`) · Bắt đầu: 2026-12-17 · Kế hoạch: `docs/KE_HOACH.md` mục 11

## (a) Trước khi làm

**Chốt hướng gì.** Làm đủ bộ nộp theo QD môn (source code, Word, PPT, demo), lấy nội dung từ nhật ký 00–07, QD, `docs/hinh/` và
`metrics/so_do.jsonl`. Không có số nào mới ngoài ảnh minh chứng chụp lúc chạy thật. Cụ thể:

1. Ảnh minh chứng chạy thật: bật cụm, chụp HDFS (4 DataNode, cây `/co_vetinh`), YARN (job Spark), Spark UI của luồng, Kafka,
   dashboard đang nhận cảnh báo; chụp cửa sổ dòng lệnh Windows thật cho các lệnh kiểm tra (nhớ: ảnh dòng lệnh phải là cửa sổ Windows).
2. Slide báo cáo cuối kỳ: dựng lại trên đúng mẫu slide đề xuất (băng HUIT, màu `0B4A8F`, gạch vàng dưới tiêu đề), mỗi slide có
   lời thuyết trình trong phần ghi chú và tên người trình bày. Script dựng: `pipeline/tools/tao_slide_bao_cao.py`.
3. Báo cáo Word theo kiểu báo cáo đồ án HUIT (bìa, mục lục tự động, danh mục hình/bảng, 5 chương, kết luận, tài liệu tham khảo, phụ lục).
   Script dựng: `pipeline/tools/tao_bao_cao_word.py`, để sửa số hay câu chữ thì chạy lại, không sửa tay file .docx.
4. Hướng dẫn: `docs/bao-cao/HUONG_DAN_CHAY.md` (cài và chạy từ đầu trên máy khác, kèm cách đóng gói source nộp);
   `docs/bao-cao/KICH_BAN_THUYET_TRINH.md` (ai nói slide nào, bao lâu, demo bấm gì, câu hỏi dễ gặp).
5. Phân công: `docs/bao-cao/PHAN_CONG.md` giữ đúng bảng slide 5 của đề xuất (nhật ký 01–06 đã ghi theo bảng này) và chia việc GĐ08.
6. Hai chỗ lệch đề xuất chưa có QD: streaming chạy phát lại thay NRT thật (QD-009), điều phối bằng script thay Airflow (QD-010).

**Các phương án đã so.**

| Việc | Phương án | Chọn? | Vì sao |
|---|---|---|---|
| Dựng slide | sửa tay trong PowerPoint / skill tạo slide mới / python-pptx nhân bản slide mẫu của đề xuất | python-pptx trên mẫu đề xuất | giữ đúng giao diện thầy đã xem; chạy lại được khi số đổi; không phải tải gì |
| Dựng Word | gõ tay / python-docx (đã dùng ở bài tập 01, `tools/build_docx.py`) | python-docx | có sẵn, sinh lại được; mục lục là trường Word, cập nhật bằng Word qua COM |
| Hình trong báo cáo | vẽ mới / dùng hình đã vẽ từ `metrics/` | dùng lại `docs/hinh/` | hình đã khớp số đo (`ghi_so_do.py ve`); vẽ mới dễ lệch |
| Ảnh minh chứng | dùng ảnh app có sẵn / chụp lại khi cụm chạy | chụp lại | thiếu ảnh HDFS, YARN, Spark UI, Kafka; QD môn yêu cầu "hình chụp minh chứng chạy thật" |
| Kiểm tra bản ra | mở bằng mắt / xuất PDF và ảnh bằng Word, PowerPoint qua COM rồi soi từng trang | xuất PDF, ảnh | Office có sẵn trên máy; bắt được chữ tràn, hình vỡ |

**Input → output dự kiến.** Input: 7 nhật ký, 10 QD, 41 hình, ~6.650 số đo, 32 ảnh app. Output trong `docs/bao-cao/`:
`Nhom4_BaoCao_DoAn_BigData_CO.docx` (+ PDF), `Nhom4_Slide_BaoCao_BigData_CO.pptx` (+ PDF), 3 file hướng dẫn và phân công; ảnh mới ở `docs/hinh/minh-chung/`.

**Kỳ vọng (ước lượng).**

- Slide: khoảng 22–26 slide cho 15–20 phút nói (giả định thời lượng vì QD môn không ghi; mỗi slide ~45 giây) + 5–7 phút demo.
- Word: khoảng 40–55 trang A4 (Times New Roman 13, giãn dòng 1,3; khoảng 30 hình và 25 bảng).
- Chụp minh chứng: bật cụm ~1 phút, streaming ~35 s (số đo QA 11/12); tổng một lượt chụp dưới 15 phút; ổ F: không giảm quá 0,5 GB.

**Sẽ đo gì.** Số trang Word, số slide, thời gian một lượt chụp minh chứng. Không thêm thí nghiệm mới vào `metrics/`.

**Đạt khi.** Mọi số trong Word và slide tra được về nhật ký hoặc `metrics/`; mọi bản đồ có Hoàng Sa, Trường Sa; không câu nào nói streaming là dữ liệu NRT thật
khi nó là phát lại; Word và slide mở được, xuất PDF không lỗi, không chữ tràn khung; bảng phân công có đủ 4 người và khớp nhật ký.

## (b) Đã làm gì

| Thời điểm (17/12/2026) | Việc | Lệnh / cách làm | Kết quả |
|---|---|---|---|
| sáng | Ghi QD-009 (streaming phát lại), QD-010 (script thay Airflow) | `docs/quyet-dinh/` | hai chỗ lệch đề xuất nay có quyết định |
| 11:58–12:00 | Bật cụm, bật demo streaming | `bat.sh` (HDFS 45,1 s, YARN 7,1 s); `demo_stream.sh bat` (52 s, gồm Kafka) | 4 DataNode, consumer `application_1797483558259_0001` |
| 12:00–12:02 | Chụp 15 trang web | `python pipeline/tools/chup_minh_chung.py --app-id ...` (Playwright, Chromium có sẵn) | `docs/hinh/minh-chung/{hdfs,yarn,spark,app}-*.png` |
| 12:01 | **Lỗi**: dashboard ghi "Demo streaming đang tắt" trong khi luồng đang chạy | so `date` Windows và WSL | đồng hồ WSL nhanh hơn Windows 18 s; app coi số đo "ở tương lai" là cũ. Sửa `app/sources.py` cho phép lệch âm tới 120 s; 11 test API vẫn qua; chụp lại |
| 12:02–12:05 | Chụp 4 cửa sổ CMD Windows thật | `tools/capture_cmd.ps1` chạy `wsl -d Ubuntu-22.04 -- bash -c "..."` | `cmd-01-kiem-tra-cum` (13 tiến trình Java, WSL còn 378 MB), `cmd-02-hdfs-co-vetinh`, `cmd-03-kafka-demo` (1.879 cảnh báo), `cmd-04-kiem-so-dong` |
| 12:04 | Kiểm số dòng sau khi tắt streaming | `chay_tat_ca.sh --bo-qua-tai --giai-doan kt` (không ghi metrics) | 8/8 bảng KHOP, 27.839.319 dòng, 45,9 s |
| 12:06 | Tắt cụm | `tat.sh` | WSL trả RAM |
| chiều | Slide (nhánh song song) | `pipeline/tools/tao_slide_bao_cao.py --pdf` | 28 slide trên mẫu đề xuất + `KICH_BAN_THUYET_TRINH.md` |
| chiều | Sơ đồ luồng theo số đo thật | `ve_so_do_luong.py --thuc-te` | `docs/hinh/luong-tong-thuc-te.png` |
| chiều | Báo cáo Word | `pipeline/tools/tao_bao_cao_word.py` (Word qua COM cập nhật mục lục, xuất PDF) | 46 trang; soát từng trang: sửa font tiêu đề theo theme, trang trắng sau danh mục, danh sách đánh số nối tiếp, code bị xuống dòng |
| tối | Xếp lại slide để mỗi người nói liền một lượt (yêu cầu của nhóm) | `THU_TU` trong `tao_slide_bao_cao.py`; bản trước lưu ở scratchpad | Khải 1–8 (5:35) → Đăng 9–14 (4:30) → Trọng 15–21 (5:30) → Sang 22–28 (4:20 + demo); hiệu năng Spark chuyển cho Trọng, kết quả chính thành slide tóm tắt cuối lượt Trọng, hạn chế và kết luận chuyển cho Sang |
| chiều | Hướng dẫn, phân công | `docs/bao-cao/HUONG_DAN_CHAY.md`, `PHAN_CONG.md`; chạy thử lệnh đóng gói | zip 31,9 MB, 227 file, không có file tên chứa token/key/.env |

## (c) Số đo

Không thêm số đo vào `metrics/` (đúng kế hoạch). Số ghi nhận khi chụp: bật cụm 65 s từ lúc gọi; đồng hồ WSL lệch +18 s so với Windows;
lúc demo streaming chạy, WSL còn 378 MB RAM dùng được (13 tiến trình Java, 6.744 MB); bước kiểm số dòng 45,9 s.

## (e) So với kỳ vọng

| Kỳ vọng | Thực tế | Đạt? | Giải thích |
|---|---|---|---|
| Slide 22–26 cho 15–20 phút | 28 slide, ~19 phút 55 giây theo kịch bản | Đạt | thêm slide 5V, thay đổi so với đề xuất, demo |
| Word 40–55 trang | 46 trang, 32 hình, 27 bảng có đánh số | Đạt | |
| Một lượt chụp minh chứng dưới 15 phút | ~8 phút (11:58–12:06) | Đạt | |
| Ổ F: không giảm quá 0,5 GB | 16,4 GB trước; ảnh mới ~6 MB | Đạt | |
| Không câu nào gọi phát lại là NRT thật | slide nào nói streaming cũng ghi "phát lại 03/2025" | Đạt | |

## (f) Bài học, việc tiếp

- Lỗi đồng hồ WSL chỉ lộ ra khi chụp lúc luồng đang chạy; nếu không chụp lại thì buổi demo sẽ hiện "đang tắt" trước mặt thầy.
- Lúc streaming chạy, WSL chỉ còn 378 MB: trước buổi demo phải tắt ứng dụng nặng trên Windows.
- Việc còn lại thuộc về nhóm: đọc và sửa phần của mình, xác nhận tỉ lệ đóng góp (đang để 25% mỗi người), hỏi thầy thời lượng, tập dượt (xem `docs/bao-cao/PHAN_CONG.md`).
