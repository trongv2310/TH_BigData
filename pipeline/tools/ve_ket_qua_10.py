"""
Vẽ hình căn cứ chọn tầm dự báo GĐ10 từ metrics/so_do.jsonl (thí nghiệm chon_tam, lần chạy mới nhất, do pipeline/du_bao/huan_luyen.py ghi):
  10-tam-du-bao.png   trái: ACC theo tầm (mô hình, giữ CO gần nhất, tự tương quan độ lệch) với vạch 0,6;
                      phải: skill score so với mốc tốt nhất kèm khoảng tin cậy 95% bootstrap theo ngày. Nền xanh = tầm đạt.
    python pipeline/tools/ve_ket_qua_10.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "pipeline" / "tools"))
from ghi_so_do import doc, gop  # noqa: E402

HINH = GOC / "docs" / "hinh"
MAU = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e34948"]
NEN, CHU, PHU, MO, LUOI, DAT = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#dff2ea"
NGUONG_ACC = 0.6
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": "#c3c2b7",
                     "axes.labelcolor": PHU, "xtick.color": MO, "ytick.color": MO, "text.color": CHU})


def khung(ax):
    ax.set_facecolor(NEN)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=LUOI, lw=0.8)
    ax.set_axisbelow(True)


def main():
    so = {(b["chi_so"], b["phuong_an"], b["nhan"]): b["gia_tri"] for b in gop(doc(giai_doan="10", thi_nghiem="chon_tam"))}
    H = sorted({int(n[2:]) for (_, _, n) in so if n.startswith("h=")})
    gt = lambda cs, pa, h: so[(cs, pa, f"h={h}")]  # noqa: E731
    N = int(so[("tam_chon", "", "")])
    dat = [h for h in H if h <= N]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.1), dpi=150)
    fig.patch.set_facecolor(NEN)
    for ax in (a1, a2):
        khung(ax)
        for h in dat:
            ax.axvspan(h - 0.45, h + 0.45, color=DAT, zorder=0)
        ax.set_xticks(H, ["mai" if h == 1 else f"+{h}" for h in H])
        ax.set_xlabel("tầm dự báo (ngày)")

    acc = [gt("acc", "hgb", h) for h in H]
    duoi, tren = [gt("acc_ci_duoi", "hgb", h) for h in H], [gt("acc_ci_tren", "hgb", h) for h in H]
    a1.fill_between(H, duoi, tren, color=MAU[0], alpha=0.15, lw=0)
    a1.plot(H, acc, "-o", color=MAU[0], lw=2, label="mô hình (ACC, CI 95%)")
    a1.plot(H, [gt("acc", "giu_co_gan_nhat", h) for h in H], "--o", color=MAU[1], lw=1.6, ms=4, label="giữ CO gần nhất (ACC)")
    a1.plot(H, [so[("tu_tuong_quan_do_lech", "", f"tre={h}")] for h in H], ":s", color=MO, lw=1.4, ms=3.5,
            label="tự tương quan độ lệch CO")
    a1.axhline(NGUONG_ACC, color=MAU[4], ls="--", lw=1.3)
    a1.text(H[-1] + 0.4, NGUONG_ACC + 0.012, "ngưỡng 0,6", color=MAU[4], ha="right", va="bottom", fontsize=8.5)
    for h, v in zip(H, acc):
        a1.annotate(f"{v:.2f}".replace(".", ","), (h, v), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8, color=MAU[0])
    a1.set_ylim(0, 0.8)
    a1.set_title("ACC của độ lệch so với khí hậu (test 2025)", loc="left", fontsize=10.5)
    a1.legend(frameon=False, fontsize=8, loc="lower left")

    ss = [gt("skill_score", "hgb", h) for h in H]
    lo = [s - gt("skill_score_ci_duoi", "hgb", h) for s, h in zip(ss, H)]
    hi = [gt("skill_score_ci_tren", "hgb", h) - s for s, h in zip(ss, H)]
    a2.errorbar(H, ss, yerr=[lo, hi], fmt="o", color=MAU[2], ecolor=MAU[2], elinewidth=1.6, capsize=4, ms=5)
    a2.axhline(0, color=MAU[4], ls="--", lw=1.3)
    for h, v in zip(H, ss):
        a2.annotate(f"{v:.3f}".replace(".", ",").replace("-", "−"), (h, v), textcoords="offset points", xytext=(9, -3), fontsize=8, color=PHU)
    a2.set_title("Skill score so với mốc tốt nhất, CI 95% bootstrap theo ngày", loc="left", fontsize=10.5)
    fig.text(0.01, 0.005, f"Nền xanh: tầm đạt cả hai tiêu chí (ACC ≥ 0,6 và cận dưới SS > 0) → dự báo {N} ngày. "
             "SS = 1 − MSE mô hình / MSE mốc tốt nhất; mốc: giữ CO gần nhất, khí hậu ô–tháng, khí hậu + k × độ lệch.",
             fontsize=7.5, color=MO)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    ra = HINH / "10-tam-du-bao.png"
    fig.savefig(ra, facecolor=NEN)
    print(ra)


if __name__ == "__main__":
    main()
