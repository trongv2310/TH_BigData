"""
Vẽ hình kết quả GĐ05 từ data/ket_qua/gd05/*.csv (do jobs/phan_tich_05.py ghi ra):
  05-ban-do-cum.png          bản đồ cụm K-Means (lưới 0,1°, có ghi chú Hoàng Sa, Trường Sa)
  05-ho-so-cum.png           CO trung bình theo tháng của từng cụm
  05-thuc-te-du-doan.png     CO 2025 theo ngày: thực tế, GBT, khí hậu ô–tháng (cả nước và Tây Bắc)
  05-dac-trung.png           độ quan trọng đặc trưng của GBT
    python pipeline/tools/ve_ket_qua_05.py
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from shapely.geometry import shape  # noqa: E402

GOC = Path(__file__).resolve().parents[2]
KQ, HINH = GOC / "data" / "ket_qua" / "gd05", GOC / "docs" / "hinh"
MAU = ["#2a78d6", "#1baf7a", "#eda100", "#eb6834", "#e87ba4", "#008300", "#6250d6", "#e34948"]
NEN, CHU, PHU, MO, LUOI = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": "#c3c2b7",
                     "axes.labelcolor": PHU, "xtick.color": MO, "ytick.color": MO, "text.color": CHU})
TEN_DT = {"clim": "khí hậu ô–tháng (2024)", "log_chay_o": "điểm cháy trong ô", "log_chay3_t0": "điểm cháy 3×3, cùng ngày",
          "log_chay3_t1": "điểm cháy 3×3, trễ 1 ngày", "log_chay3_t2": "điểm cháy 3×3, trễ 2 ngày", "frp3_t0": "FRP 3×3",
          "gio_u_tb": "gió ECMWF u", "gio_v_tb": "gió ECMWF v", "nhiet_do": "nhiệt độ", "do_am": "độ ẩm", "ap_suat": "áp suất",
          "may": "mây", "toc_do_gio": "tốc độ gió", "mua_ngay": "mưa trong ngày", "sin_t": "mùa (sin tháng)",
          "cos_t": "mùa (cos tháng)", "lat_tam": "vĩ độ", "lon_tam": "kinh độ"}


def khung(ax):
    ax.set_facecolor(NEN)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=LUOI, lw=0.8)
    ax.set_axisbelow(True)


def ban_do_cum(cum):
    gj = json.loads((GOC / "data" / "raw" / "ranh_gioi" / "gadm41_VNM_0.json").read_text(encoding="utf-8"))
    k = int(cum["cum"].max()) + 1
    luoi = np.full((152, 74), np.nan)
    d = cum[(cum["o_lat"] < 152) & (cum["o_lon"] < 74)]
    luoi[d["o_lat"].astype(int), d["o_lon"].astype(int)] = d["cum"]
    fig, ax = plt.subplots(figsize=(7.2, 8), dpi=150)
    fig.patch.set_facecolor(NEN)
    ax.pcolormesh(102.1 + np.arange(75) * 0.1, 8.2 + np.arange(153) * 0.1, luoi, cmap=ListedColormap(MAU[:k]),
                  vmin=-0.5, vmax=k - 0.5, shading="flat")
    for f in gj["features"]:
        g = shape(f["geometry"])
        for p in getattr(g, "geoms", [g]):
            ax.plot(*p.exterior.xy, color="#3a3a38", lw=0.5)
    for lon, lat, chu in ((112.0, 16.5, "QĐ. Hoàng Sa\n(Việt Nam)"), (114.0, 10.0, "QĐ. Trường Sa\n(Việt Nam)")):
        ax.plot(lon, lat, marker="o", ms=4, color=PHU)
        ax.text(lon, lat - 0.45, chu, ha="center", va="top", fontsize=7.5, color=PHU)
    ax.set_xlim(101.5, 115.5); ax.set_ylim(7.6, 23.8); ax.set_aspect("equal"); ax.set_facecolor("#f4f6f8")
    for i in range(k):
        n = int((cum["cum"] == i).sum())
        ax.plot([], [], "s", color=MAU[i], ms=8, label=f"cụm {i} ({n} ô)")
    ax.legend(frameon=False, loc="lower right", fontsize=8.5, labelcolor=PHU)
    ax.set_title(f"K-Means {k} cụm theo hồ sơ CO 12 tháng + mật độ cháy", loc="left", fontsize=11)
    fig.text(0.01, 0.01, "Cụm đánh số theo CO trung bình tăng dần. Ô chạm đất liền VN, đủ 12 tháng dữ liệu. Ranh giới GADM 4.1.",
             fontsize=7.5, color=MO)
    fig.savefig(HINH / "05-ban-do-cum.png", facecolor=NEN, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


def ho_so_cum(tom):
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=150)
    fig.patch.set_facecolor(NEN)
    khung(ax)
    for _, r in tom.iterrows():
        i = int(r["cum"])
        ax.plot(range(1, 13), [r[f"co_t{m:02d}"] for m in range(1, 13)], color=MAU[i], lw=2, marker="o", ms=3.5,
                label=f"cụm {i}: {int(r['so_o'])} ô, {r['chay_moi_nam_tb']:.0f} điểm cháy/năm/ô")
    ax.set_xticks(range(1, 13), [f"T{m}" for m in range(1, 13)])
    ax.set_ylabel("Cột CO trung bình (mol/m²)")
    ax.legend(frameon=False, fontsize=8, labelcolor=PHU, loc="upper right")
    ax.set_title("Hồ sơ CO theo tháng của từng cụm (trung bình 2024–2025)", loc="left", fontsize=11.5)
    fig.tight_layout()
    fig.savefig(HINH / "05-ho-so-cum.png", facecolor=NEN)
    plt.close(fig)


def thuc_te_du_doan(v):
    fig, axs = plt.subplots(2, 1, figsize=(10, 6.4), dpi=150, sharex=True)
    fig.patch.set_facecolor(NEN)
    for ax, vung in zip(axs, ("Cả nước", "Tây Bắc")):
        khung(ax)
        d = v[v["vung"] == vung].sort_values("ngay")
        x = pd.to_datetime(d["ngay"])
        ax.plot(x, d["co_thuc_te"], color="#9ec5f4", lw=0.8, label="thực tế (vệ tinh)")
        ax.plot(x, d["co_gbt"], color=MAU[3], lw=1.4, label="GBT ước lượng")
        ax.plot(x, d["co_khi_hau"], color=PHU, lw=1.2, ls="--", label="khí hậu ô–tháng 2024")
        ax.set_title(vung, loc="left", fontsize=10.5)
        ax.set_ylabel("mol/m²")
    axs[0].legend(frameon=False, ncol=3, fontsize=8.5, labelcolor=PHU, loc="lower left", bbox_to_anchor=(0, 1.08))
    fig.suptitle("Năm 2025 (không dùng để huấn luyện): CO trung bình ngày, thực tế so với ước lượng", x=0.01, ha="left", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(HINH / "05-thuc-te-du-doan.png", facecolor=NEN)
    plt.close(fig)


def dac_trung(dt):
    dt = dt.sort_values("do_quan_trong")
    fig, ax = plt.subplots(figsize=(8, 5.2), dpi=150)
    fig.patch.set_facecolor(NEN)
    ax.set_facecolor(NEN)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.xaxis.grid(True, color=LUOI, lw=0.8); ax.set_axisbelow(True)
    b = ax.barh([TEN_DT.get(t, t) for t in dt["dac_trung"]], dt["do_quan_trong"], color=MAU[0], edgecolor=NEN)
    ax.bar_label(b, labels=[f"{v:.3f}" for v in dt["do_quan_trong"]], padding=2, fontsize=7.5, color=PHU)
    ax.set_xlabel("Độ quan trọng (GBT, tổng = 1)")
    ax.set_title("Đặc trưng nào giúp GBT ước lượng CO ô–ngày", loc="left", fontsize=11.5)
    fig.tight_layout()
    fig.savefig(HINH / "05-dac-trung.png", facecolor=NEN)
    plt.close(fig)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ban_do_cum(pd.read_csv(KQ / "cum_o.csv"))
    ho_so_cum(pd.read_csv(KQ / "cum_tom_tat.csv"))
    thuc_te_du_doan(pd.read_csv(KQ / "hoi_quy_vung_ngay.csv"))
    dac_trung(pd.read_csv(KQ / "hoi_quy_dac_trung.csv"))
    print("Da ve 4 hinh 05-*.png")


if __name__ == "__main__":
    main()
