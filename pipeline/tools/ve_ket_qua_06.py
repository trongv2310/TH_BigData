"""
Vẽ hình GĐ06 từ data/app/stream/thi_nghiem/so_do_stream.jsonl (số đo từng micro-batch của 3 lần thí nghiệm):
  06-do-tre-theo-batch.png  độ trễ trung bình và p95 của từng batch, theo cấu hình
    python pipeline/tools/ve_ket_qua_06.py
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

GOC = Path(__file__).resolve().parents[2]
NEN, PHU, MO, LUOI = "#fcfcfb", "#52514e", "#898781", "#e1e0d9"
MAU = {"trigger_5s": "#2a78d6", "trigger_30s": "#eb6834", "toi_da_5s": "#1baf7a"}
TEN = {"trigger_5s": "trigger 5 s, 5.000 bản ghi/s", "trigger_30s": "trigger 30 s, 5.000 bản ghi/s",
       "toi_da_5s": "trigger 5 s, producer tối đa (~14.900 bản ghi/s)"}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": "#c3c2b7",
                         "axes.labelcolor": PHU, "xtick.color": MO, "ytick.color": MO})
    d = [json.loads(l) for l in open(GOC / "data" / "app" / "stream" / "thi_nghiem" / "so_do_stream.jsonl", encoding="utf-8")]
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=150)
    fig.patch.set_facecolor(NEN)
    ax.set_facecolor(NEN)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=LUOI, lw=0.8)
    for pa, mau in MAU.items():
        b = [r for r in d if r["phuong_an"] == pa]
        x = list(range(1, len(b) + 1))
        ax.plot(x, [r["do_tre_tb_s"] for r in b], color=mau, lw=2, marker="o", ms=4, label=f"{TEN[pa]}: trung bình")
        ax.plot(x, [r["do_tre_p95_s"] for r in b], color=mau, lw=1, ls="--", label="p95")
    ax.set_xlabel("Thứ tự micro-batch có dữ liệu")
    ax.set_ylabel("Độ trễ (giây, từ lúc gửi tới lúc ghi xong cảnh báo)")
    ax.legend(frameon=False, fontsize=7.5, labelcolor=PHU, ncol=2, loc="upper right")
    ax.set_title("Độ trễ trong hệ thống của từng micro-batch, phát lại 389.396 điểm ảnh (03/2025)", loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(GOC / "docs" / "hinh" / "06-do-tre-theo-batch.png", facecolor=NEN)
    plt.close(fig)
    print("Da ve 06-do-tre-theo-batch.png")


if __name__ == "__main__":
    main()
