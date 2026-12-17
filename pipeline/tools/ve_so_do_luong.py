"""
Vẽ sơ đồ luồng tổng của hệ thống ra docs/hinh/luong-tong.png (dùng ở đầu docs/KE_HOACH.md).
Con số trên hình là ƯỚC LƯỢNG lúc lập kế hoạch (căn cứ ghi trong KE_HOACH.md); cập nhật SO_LIEU khi đã đo thật.

    python pipeline/tools/ve_so_do_luong.py              # bản kế hoạch, số ước lượng
    python pipeline/tools/ve_so_do_luong.py --thuc-te    # bản đã làm (GĐ08), số đo thật → docs/hinh/luong-tong-thuc-te.png
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

GOC = Path(__file__).resolve().parents[2]
XANH, CAM, XAM = "#2a78d6", "#eb6834", "#52514e"
NEN, CHU, CHU_MO = "#fcfcfb", "#0b0b0b", "#898781"

# (khoá, x, y, rộng, cao, màu, tiêu đề, dòng phụ)
HOP = [
    # nguồn
    ("offl", 0.2, 6.9, 2.6, 1.0, XANH, "Sentinel-5P CO lịch sử", "NetCDF · 01/2024–12/2025\n~1.050 quỹ đạo qua VN"),
    ("firms", 0.2, 5.6, 2.6, 1.0, XANH, "NASA FIRMS", "CSV theo năm · VIIRS + MODIS\n~240 nghìn điểm cháy"),
    ("meteo", 0.2, 4.3, 2.6, 1.0, XANH, "Open-Meteo", "JSON · gió, mưa, nhiệt độ\ntheo giờ, theo ô lưới"),
    ("nrt", 0.2, 1.4, 2.6, 1.0, CAM, "S5P NRT + FIRMS NRT", "~2–3 file/ngày qua VN\ntrễ ~0,9 giờ sau khi chụp"),
    # thu thập
    ("tai", 3.5, 5.6, 2.6, 1.0, XANH, "GĐ02 · Thu thập", "Harmony cắt khung VN\n~5 GB .nc, ~0,1 GB CSV/JSON"),
    ("prod", 3.5, 1.4, 2.6, 1.0, CAM, "GĐ06 · Producer", "hỏi CMR / FIRMS mỗi 10 phút\nbỏ file đã nhận"),
    # lưu trữ
    ("hdfs", 6.8, 5.5, 2.9, 1.8, XANH, "GĐ03 · HDFS (4 DataNode)",
     "raw/s5p  (giữ vài tháng .nc)\ns5p_co/date=…  Parquet\nfirms/   weather/\n~9 triệu dòng · ~0,3 GB"),
    ("kafka", 6.8, 1.4, 2.9, 1.0, CAM, "Kafka", "topic s5p_nrt, firms_nrt\n~20 nghìn bản ghi / file NRT"),
    # xử lý
    ("spark", 10.4, 5.6, 3.0, 1.6, XANH, "GĐ04–05 · Spark on YARN",
     "lọc qa > 0,5 · gộp lưới 0,1°/ngày\nghép điểm cháy + thời tiết\nSQL · K-Means · hồi quy"),
    ("sss", 10.4, 1.4, 3.0, 1.2, CAM, "GĐ06 · Structured Streaming", "lọc qa · gán ô lưới\nso ngưỡng P95 cùng tháng"),
    # kết quả
    ("kq", 14.1, 5.6, 2.6, 1.6, XANH, "Kết quả batch", "bảng ô–ngày ~3,7 triệu dòng\nmô hình, cụm, bất thường\n(HDFS /output)"),
    ("cb", 14.1, 1.4, 2.6, 1.2, CAM, "Cảnh báo", "ô CO cao bất thường\nghi HDFS + topic canh_bao"),
    ("dash", 14.1, 3.6, 2.6, 1.1, XAM, "GĐ07 · Dashboard", "bản đồ, biểu đồ, cảnh báo\n+ metrics/so_do.jsonl"),
]
# bản đã làm: số đo thật từ nhật ký 02–09 (thay dòng phụ của hộp cùng khoá)
THUC_TE = {
    "offl": ("Sentinel-5P CO L2 (OFFL)", "NetCDF · 01/2024–12/2025\n1.045/1.050 quỹ đạo, 488 MB"),
    "firms": ("NASA FIRMS", "CSV · VIIRS + MODIS\n241.457 điểm cháy"),
    "meteo": ("Open-Meteo", "JSON · 137 điểm 0,5°\n2.403.528 dòng giờ"),
    "nrt": ("S5P NRTI + FIRMS 24 giờ", "hỏi NASA CMR mỗi 10 phút\ntrễ NASA 43–51 phút (QD-011)"),
    "tai": ("GĐ02 · Thu thập", "Harmony cắt khung + biến\n0,30 MB/quỹ đạo (QD-006)"),
    "prod": ("GĐ06/09 · Producer", "thật: ~20 nghìn điểm/lượt bay\nphát lại: tới 14.941 bản ghi/s"),
    "hdfs": ("GĐ03 · HDFS (4 DataNode)",
             "raw/ 637,6 MB (cả 24 tháng .nc)\ns5p_co/date=… 7.987.247 dòng\nParquet zstd, nhân bản 2\n8 bảng · 27,8 triệu dòng"),
    "kafka": ("Kafka 4.1.2 (KRaft)", "topic co_vetinh_s5p (3 partition)\nco_vetinh_canh_bao"),
    "spark": ("GĐ04–05 · Spark on YARN",
              "lọc qa > 0,5 · gộp lưới 0,1°/ngày\nghép điểm cháy 3×3 + thời tiết\nSQL · K-Means · GBT · P95"),
    "sss": ("GĐ06 · Structured Streaming", "foreachBatch, trigger 5–10 s\nthật: xử lý ~40 s · phát lại: 5,3 s"),
    "kq": ("Kết quả batch", "o_ngay 3.297.596 dòng\ncụm, hồi quy, 134.973 ngưỡng\n(HDFS /output)"),
    "cb": ("Cảnh báo", "ô đất liền VN vượt P95\nHDFS + topic + file cho app"),
    "dash": ("GĐ07 · Dashboard", "8 màn, Starlette + JS\n+ metrics/so_do.jsonl"),
}
MUI_TEN = [
    ("offl", "tai"), ("firms", "tai"), ("meteo", "tai"), ("tai", "hdfs"), ("hdfs", "spark"), ("spark", "kq"),
    ("nrt", "prod"), ("prod", "kafka"), ("kafka", "sss"), ("sss", "cb"), ("kq", "dash"), ("cb", "dash"),
]


def main():
    thuc_te = "--thuc-te" in sys.argv
    if thuc_te:
        global HOP
        HOP = [(k, x, y, w, h, mau, *THUC_TE[k]) for k, x, y, w, h, mau, _, _ in HOP]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    plt.rcParams.update({"font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(17, 8.6), dpi=130)
    fig.patch.set_facecolor(NEN)
    ax.set_facecolor(NEN)
    ax.set_xlim(0, 16.9)
    ax.set_ylim(0.3, 8.7)
    ax.axis("off")
    for x, ten in ((1.5, "NGUỒN"), (4.8, "THU THẬP"), (8.25, "LƯU TRỮ"), (11.9, "XỬ LÝ"), (15.4, "KẾT QUẢ")):
        ax.text(x, 8.35, ten, ha="center", va="center", fontsize=11, color=CHU_MO, weight="bold")
    ax.text(0.2, 3.85, "NHÁNH BATCH (lịch sử) ↑", fontsize=9.5, color=XANH, weight="bold")
    ax.text(0.2, 2.75, "NHÁNH STREAMING (gần thực" + (": dữ liệu thật NASA, phát lại dự phòng" if thuc_te else "") + ") ↓", fontsize=9.5, color=CAM, weight="bold")
    ax.plot([0.2, 13.6], [3.3, 3.3], color="#e1e0d9", lw=1, ls="--")

    tam = {}
    for k, x, y, w, h, mau, tieu_de, phu in HOP:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    fc=mau + "1a", ec=mau, lw=1.6))
        ax.text(x + w / 2, y + h - 0.2, tieu_de, ha="center", va="top", fontsize=10, color=CHU, weight="bold")
        ax.text(x + w / 2, y + h - 0.5, phu, ha="center", va="top", fontsize=8.6, color="#52514e", linespacing=1.35)
        tam[k] = (x, y, w, h)

    def canh(k, huong):
        x, y, w, h = tam[k]
        return {"phai": (x + w, y + h / 2), "trai": (x, y + h / 2), "tren": (x + w / 2, y + h),
                "duoi": (x + w / 2, y)}[huong]

    for a, b in MUI_TEN:
        xa, ya, wa, ha = tam[a]
        xb, yb, wb, hb = tam[b]
        if b == "dash":
            p0, p1 = canh(a, "duoi" if a == "kq" else "tren"), canh(b, "tren" if a == "kq" else "duoi")
        else:
            p0, p1 = canh(a, "phai"), canh(b, "trai")
        mau = CAM if a in ("nrt", "prod", "kafka", "sss", "cb") else XANH
        ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=14, lw=1.4, color=mau,
                                     connectionstyle="arc3,rad=0.0"))
    # ngưỡng P95 tính từ batch, nhánh streaming dùng lại
    ax.add_patch(FancyArrowPatch((11.9, 5.6), (11.9, 2.6), arrowstyle="-|>", mutation_scale=14, lw=1.2,
                                 color=XAM, ls=(0, (4, 3))))
    ax.text(12.0, 4.1, "ngưỡng P95\ntheo ô–tháng", fontsize=8.5, color=XAM, va="center")
    chu_thich = ("Số trên hình là số đo thật (nhật ký 02–09, metrics/so_do.jsonl). Điều phối cả pipeline: chay_tat_ca.sh (QD-010)."
                 if thuc_te else "Số trên hình là ước lượng lúc lập kế hoạch (10/12/2026), căn cứ ở docs/KE_HOACH.md; "
                 "số đo thật ghi trong metrics/so_do.jsonl và nhật ký từng giai đoạn.")
    ax.text(0.2, 0.45, chu_thich, fontsize=8.5, color=CHU_MO)
    ra = GOC / "docs" / "hinh" / ("luong-tong-thuc-te.png" if thuc_te else "luong-tong.png")
    fig.savefig(ra, facecolor=NEN, bbox_inches="tight", pad_inches=0.15)
    print(f"Da ve {ra}")


if __name__ == "__main__":
    main()
