# pipeline

Code của đồ án giám sát CO trên Việt Nam từ vệ tinh. Tài liệu chính nằm ở thư mục cha:
`../AGENTS.md` (quy ước), `../docs/KE_HOACH.md` (kế hoạch), `../docs/STATUS.md` (đang tới đâu).

| Thư mục | Nội dung |
|---|---|
| `tools/ghi_so_do.py` | ghi, xem, vẽ, xuất CSV số đo trong `../metrics/so_do.jsonl` |
| `tools/kiem_ke_du_lieu.py` | đếm file, dung lượng, điểm ảnh của dữ liệu thô đang có |
| `tools/uoc_luong_kich_thuoc.py` | đo thử byte/dòng theo định dạng lưu (CSV, Parquet...) |
| `tools/uoc_luong_luoi.py` | đo thử số ô có dữ liệu theo độ phân giải lưới |
| `tools/ve_so_do_luong.py` | vẽ `../docs/hinh/luong-tong.png` |

Repo này không chứa dữ liệu, số đo hay khoá (xem `.gitignore`).

## Công cụ hỗ trợ

Trong quá trình làm đồ án, nhóm có dùng Claude (Anthropic) để hỗ trợ viết code và tài liệu.
