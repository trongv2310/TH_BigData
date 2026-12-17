"""
Vẽ hình kết quả GĐ04 từ data/ket_qua/*.csv (do jobs/xu_ly_o_ngay.py --tong-hop ghi ra):
  04-co-vung-thang.png   CO trung bình theo tháng của các vùng trọng tâm và cả nước
  04-chay-vung-thang.png số điểm cháy theo tháng, cùng các vùng
  04-do-phu-ngay.png     số ô đất liền VN có dữ liệu CO mỗi ngày
  04-ban-do-co-mua.png   bản đồ CO trung bình mùa khô (T1–T4) và mùa mưa (T6–T10) trên lưới 0,1°

Bản đồ vẽ đường biên VN từ GADM và ghi chú quần đảo Hoàng Sa, Trường Sa (Việt Nam) nằm ngoài khung dữ liệu.
    python pipeline/tools/ve_ket_qua_04.py
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from shapely.geometry import shape  # noqa: E402

GOC = Path(__file__).resolve().parents[2]
KQ, HINH = GOC / "data" / "ket_qua", GOC / "docs" / "hinh"
MAU = {"Cả nước": "#52514e", "Tây Bắc": "#2a78d6", "Hà Nội": "#eb6834", "TP.HCM": "#1baf7a", "ĐBSCL": "#eda100"}
NEN, CHU, PHU, MO, LUOI = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
CAM = LinearSegmentedColormap.from_list("cam", ["#fdf0e8", "#f6b28f", "#eb6834", "#b3410f", "#5e2006"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": "#c3c2b7",
                     "axes.labelcolor": PHU, "xtick.color": MO, "ytick.color": MO, "text.color": CHU})


def khung(ax):
    ax.set_facecolor(NEN)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=LUOI, lw=0.8)
    ax.set_axisbelow(True)


def duong_theo_vung(df, cot, ra, tieu_de, truc_y, chu_thich):
    fig, ax = plt.subplots(figsize=(10, 4.4), dpi=150)
    fig.patch.set_facecolor(NEN)
    khung(ax)
    thang = sorted(df["thang"].unique())
    for vung, mau in MAU.items():
        d = df[df["vung"] == vung].set_index("thang").reindex(thang)
        ax.plot(range(len(thang)), d[cot], color=mau, lw=2 if vung != "Cả nước" else 2.6, marker="o", ms=3.5, label=vung)
    ax.set_xticks(range(len(thang)), [t[2:].replace("-", "/") for t in thang], rotation=45, ha="right")
    ax.set_ylabel(truc_y)
    ax.legend(frameon=False, ncol=5, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=8.5, labelcolor=PHU)
    ax.set_title(tieu_de, loc="left", fontsize=11.5, pad=30)
    fig.text(0.01, 0.01, chu_thich, fontsize=7.5, color=MO)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(HINH / ra, facecolor=NEN)
    plt.close(fig)


def ve_bien(ax, gj):
    for f in gj["features"]:
        g = shape(f["geometry"])
        for p in getattr(g, "geoms", [g]):
            x, y = p.exterior.xy
            ax.plot(x, y, color="#3a3a38", lw=0.5)


def ban_do(o_mua):
    gj = json.loads((GOC / "data" / "raw" / "ranh_gioi" / "gadm41_VNM_0.json").read_text(encoding="utf-8"))
    vmin, vmax = np.nanpercentile(o_mua["co_tb"], [2, 98])
    fig, axs = plt.subplots(1, 2, figsize=(11, 6.6), dpi=150)
    fig.patch.set_facecolor(NEN)
    for ax, (mua, ten) in zip(axs, (("kho", "Mùa khô (tháng 1–4)"), ("mua", "Mùa mưa (tháng 6–10)"))):
        d = o_mua[(o_mua["mua"] == mua) & (o_mua["o_lat"] < 152) & (o_mua["o_lon"] < 74)]   # bỏ hàng ô ở đúng mép khung (lon = 109,5)
        luoi = np.full((152, 74), np.nan)
        luoi[d["o_lat"].astype(int), d["o_lon"].astype(int)] = d["co_tb"]
        x = 102.1 + np.arange(75) * 0.1
        y = 8.2 + np.arange(153) * 0.1
        im = ax.pcolormesh(x, y, luoi, cmap=CAM, vmin=vmin, vmax=vmax, shading="flat")
        ve_bien(ax, gj)
        ax.plot([102.1, 109.5, 109.5, 102.1, 102.1], [8.2, 8.2, 23.4, 23.4, 8.2], color=MO, lw=0.8, ls="--")
        for lon, lat, chu in ((112.0, 16.5, "QĐ. Hoàng Sa\n(Việt Nam)"), (114.0, 10.0, "QĐ. Trường Sa\n(Việt Nam)")):
            ax.plot(lon, lat, marker="o", ms=4, color="#2a78d6")
            ax.text(lon, lat - 0.45, chu, ha="center", va="top", fontsize=7.5, color=PHU)
        ax.set_xlim(101.5, 115.5)
        ax.set_ylim(7.6, 23.8)
        ax.set_aspect("equal")
        ax.set_facecolor("#f4f6f8")
        ax.set_title(ten, loc="left", fontsize=11)
        ax.tick_params(labelsize=7.5)
    cb = fig.colorbar(im, ax=axs, orientation="horizontal", fraction=0.04, pad=0.06)
    cb.set_label("Cột CO trung bình (mol/m²), điểm ảnh qa > 0,5, 2024–2025")
    fig.suptitle("CO trên Việt Nam theo mùa, lưới 0,1°", x=0.02, ha="left", fontsize=12.5)
    fig.text(0.01, 0.01, "Nguồn: Sentinel-5P TROPOMI (NASA GES DISC). Khung nét đứt: vùng có dữ liệu. "
             "Ranh giới: GADM 4.1. Hai quần đảo nằm ngoài khung dữ liệu nên chỉ đánh dấu vị trí.", fontsize=7.5, color=MO)
    fig.savefig(HINH / "04-ban-do-co-mua.png", facecolor=NEN, bbox_inches="tight", pad_inches=0.2)
    plt.close(fig)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    vt = pd.read_csv(KQ / "vung_thang.csv")
    duong_theo_vung(vt, "co_tb", "04-co-vung-thang.png", "Cột CO trung bình theo tháng, 2024–2025",
                    "mol/m² (trung bình các ô–ngày)", "Ô có ≥ 50% diện tích là đất liền VN; điểm ảnh qa > 0,5. Nguồn: bảng o_ngay trên HDFS.")
    duong_theo_vung(vt, "so_diem_chay", "04-chay-vung-thang.png", "Số điểm cháy FIRMS theo tháng (chỉ ô–ngày có dữ liệu CO)",
                    "Số lần phát hiện", "Đếm trên các ô–ngày có CO dùng được, nên thấp hơn tổng FIRMS: ngày mây che không có CO.")
    dp = pd.read_csv(KQ / "do_phu_ngay.csv", parse_dates=["ngay"]).sort_values("ngay")
    fig, ax = plt.subplots(figsize=(10, 3.8), dpi=150)
    fig.patch.set_facecolor(NEN)
    khung(ax)
    ax.plot(dp["ngay"], dp["so_o_dat_vn"], color="#9ec5f4", lw=0.8, label="từng ngày")
    ax.plot(dp["ngay"], dp["so_o_dat_vn"].rolling(30, center=True, min_periods=10).mean(), color="#2a78d6", lw=2.2,
            label="trung bình trượt 30 ngày")
    ax.axhline(2787, color=MO, lw=0.8, ls="--")
    ax.text(dp["ngay"].iloc[-1], 2787 * 0.985, "tối đa 2.787 ô đất liền VN (≥ 50% diện tích)", fontsize=7.5, color=MO,
            ha="right", va="top")
    ax.set_ylabel("Số ô có dữ liệu")
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, fontsize=8.5, labelcolor=PHU)
    ax.set_title("Độ phủ: số ô đất liền VN có CO dùng được mỗi ngày", loc="left", fontsize=11.5, pad=30)
    fig.tight_layout()
    fig.savefig(HINH / "04-do-phu-ngay.png", facecolor=NEN)
    plt.close(fig)
    ban_do(pd.read_csv(KQ / "o_mua.csv"))
    print("Da ve 4 hinh 04-*.png vao docs/hinh/")


if __name__ == "__main__":
    main()
