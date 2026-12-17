"""
Ghi và vẽ số đo của đồ án. Mọi bước (tải, lưu trữ, Spark, streaming...) ghi số đo vào CÙNG một file
để nhật ký, báo cáo và dashboard đọc chung một nguồn.

File số đo: <gốc đồ án>/metrics/so_do.jsonl, mỗi dòng một bản ghi JSON. Đổi file bằng biến môi trường SO_DO_FILE.
Phần ghi chỉ dùng thư viện chuẩn, chạy được cả trong WSL chưa cài gì (Python >= 3.8). Phần vẽ cần matplotlib.

Một bản ghi gồm:
    thoi_diem   lúc ghi, giờ máy kèm múi giờ (2026-12-10T15:30:12+07:00)
    lan_chay    mã lần chạy, các bản ghi của cùng một tiến trình có chung mã
    giai_doan   "00".."08", khớp tên file docs/nhat-ky/NN-*.md
    thi_nghiem  tên thí nghiệm, chữ thường không dấu (dinh_dang_luu_tru)
    phuong_an   phương án đang đo (parquet_zstd); để "" nếu không so sánh
    chi_so      tên chỉ số (dung_luong, thoi_gian_chay...)
    nhan        chiều phân nhóm của số đo (ngày, tháng, tên nguồn...); để "" nếu không có
    gia_tri     số
    don_vi      MB, s, dong, %...
    ghi_chu     chữ tự do

Dùng trong code (thêm pipeline/tools vào sys.path hoặc chạy từ thư mục đó):
    from ghi_so_do import ghi, bam_gio
    ghi("03", "dinh_dang_luu_tru", "dung_luong", 41.2, "MB", phuong_an="parquet_zstd")
    with bam_gio("04", "tong_hop_luoi", phuong_an="yarn_4_executor"):
        chay_job()                       # ghi chi_so=thoi_gian_chay, don_vi=s

Dùng dòng lệnh:
    python pipeline/tools/ghi_so_do.py ghi --giai-doan 03 --thi-nghiem dinh_dang_luu_tru \
        --chi-so dung_luong --gia-tri 41.2 --don-vi MB --phuong-an parquet_zstd
    python pipeline/tools/ghi_so_do.py xem --giai-doan 00
    python pipeline/tools/ghi_so_do.py ve --thi-nghiem kiem_ke_du_lieu --chi-so dung_luong_theo_nguon \
        --ra docs/hinh/00-dung-luong-theo-nguon.png --tieu-de "Dung lượng dữ liệu thô theo nguồn"
    python pipeline/tools/ghi_so_do.py xuat-csv              # ra metrics/so_do.csv để mở bằng Excel

Khi một chỉ số được đo nhiều lần, "ve" và "xem" mặc định lấy lần chạy mới nhất của từng nhóm
(trung bình nếu lần đó đo lặp nhiều lần); --gop tat-ca để lấy trung bình mọi lần.
"""
import argparse
import contextlib
import csv
import datetime as dt
import json
import math
import os
import statistics
import sys
import time
import uuid
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
FILE_MAC_DINH = GOC / "metrics" / "so_do.jsonl"
TRUONG = ["thoi_diem", "lan_chay", "giai_doan", "thi_nghiem", "phuong_an", "chi_so", "nhan",
          "gia_tri", "don_vi", "ghi_chu"]
KHOA = ("giai_doan", "thi_nghiem", "phuong_an", "chi_so", "nhan")
LAN_CHAY = os.environ.get("LAN_CHAY") or f"{dt.datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"


def file_so_do(file=None):
    return Path(file or os.environ.get("SO_DO_FILE") or FILE_MAC_DINH)


def ghi(giai_doan, thi_nghiem, chi_so, gia_tri, don_vi="", phuong_an="", nhan="", ghi_chu="", file=None):
    """Thêm một bản ghi vào file số đo và trả về bản ghi đó."""
    if isinstance(gia_tri, bool) or not isinstance(gia_tri, (int, float)) or not math.isfinite(gia_tri):
        raise ValueError(f"gia_tri phai la so huu han, nhan duoc {gia_tri!r} ({chi_so})")
    ban_ghi = {
        "thoi_diem": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "lan_chay": LAN_CHAY,
        "giai_doan": str(giai_doan),
        "thi_nghiem": thi_nghiem,
        "phuong_an": phuong_an,
        "chi_so": chi_so,
        "nhan": str(nhan),
        "gia_tri": gia_tri,
        "don_vi": don_vi,
        "ghi_chu": ghi_chu,
    }
    f = file_so_do(file)
    f.parent.mkdir(parents=True, exist_ok=True)
    with open(f, "a", encoding="utf-8", newline="\n") as out:
        out.write(json.dumps(ban_ghi, ensure_ascii=False) + "\n")
    return ban_ghi


def ghi_nhieu(danh_sach, file=None, **mac_dinh):
    """Ghi nhiều bản ghi; mac_dinh là các trường chung (giai_doan, thi_nghiem...)."""
    return [ghi(**{**mac_dinh, **bg}, file=file) for bg in danh_sach]


@contextlib.contextmanager
def bam_gio(giai_doan, thi_nghiem, phuong_an="", nhan="", ghi_chu="", chi_so="thoi_gian_chay", file=None):
    """Đo thời gian chạy khối lệnh bên trong và ghi lại (đơn vị giây). Không ghi nếu khối lệnh lỗi."""
    t0 = time.perf_counter()
    yield
    ghi(giai_doan, thi_nghiem, chi_so, round(time.perf_counter() - t0, 3), "s",
        phuong_an=phuong_an, nhan=nhan, ghi_chu=ghi_chu, file=file)


def doc(file=None, **loc):
    """Đọc mọi bản ghi, lọc theo trường bằng đúng giá trị (giá trị dạng list = một trong các giá trị)."""
    f = file_so_do(file)
    if not f.exists():
        return []
    ket_qua = []
    with open(f, encoding="utf-8") as src:
        for so_dong, dong in enumerate(src, 1):
            if not dong.strip():
                continue
            try:
                bg = json.loads(dong)
            except json.JSONDecodeError:
                print(f"! bo qua dong {so_dong} hong trong {f}", file=sys.stderr)
                continue
            if all(v is None or (bg.get(k) in v if isinstance(v, (list, tuple, set)) else bg.get(k) == v)
                   for k, v in loc.items()):
                ket_qua.append(bg)
    return ket_qua


def gop(ban_ghi, cach="moi-nhat"):
    """Gộp theo khoá (giai_doan, thi_nghiem, phuong_an, chi_so, nhan).

    Trả về list dict: khoá + gia_tri (trung bình), do_lech (độ lệch chuẩn, 0 nếu 1 lần đo), so_lan, don_vi.
    cach="moi-nhat": chỉ dùng các lần đo thuộc lần chạy mới nhất của khoá đó; "tat-ca": mọi lần đo.
    """
    nhom = {}
    for bg in ban_ghi:
        nhom.setdefault(tuple(bg.get(k, "") for k in KHOA), []).append(bg)
    ra = []
    for khoa, ds in nhom.items():
        if cach == "moi-nhat":
            moi = max(b["lan_chay"] for b in ds)
            ds = [b for b in ds if b["lan_chay"] == moi]
        vals = [b["gia_tri"] for b in ds]
        ra.append({**dict(zip(KHOA, khoa)),
                   "gia_tri": statistics.fmean(vals),
                   "do_lech": statistics.stdev(vals) if len(vals) > 1 else 0.0,
                   "so_lan": len(vals),
                   "don_vi": ds[-1].get("don_vi", ""),
                   "ghi_chu": ds[-1].get("ghi_chu", "")})
    return ra


# ---------- vẽ (bảng màu theo skill dataviz: màu cố định theo thứ tự, nền sáng, lưới mờ) ----------
MAU = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
NEN, CHU, CHU_PHU, CHU_MO, LUOI, TRUC = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"


def _so_dep(x):
    if x == 0:
        return "0"
    if abs(x) >= 100:
        return f"{x:,.0f}".replace(",", ".")
    if abs(x) >= 1:
        return f"{x:.1f}".replace(".", ",")
    return f"{x:.3g}".replace(".", ",")


def ve(ban_ghi_gop, ra, kieu="cot", tieu_de="", truc_x="", truc_y="", ghi_gia_tri=False, sap_xep="nhan",
       chu_thich="", log=False):
    """Vẽ biểu đồ PNG từ kết quả gop().

    Trục x là `nhan`; mỗi `phuong_an` là một nhóm màu. Nếu mọi bản ghi có cùng nhan, trục x là phuong_an.
    kieu: cot (cột đứng), ngang (thanh ngang), duong (đường).
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if not ban_ghi_gop:
        raise SystemExit("Khong co so do nao khop bo loc, khong ve.")
    nhans = {b["nhan"] for b in ban_ghi_gop}
    pas = {b["phuong_an"] for b in ban_ghi_gop}
    if len({b["chi_so"] for b in ban_ghi_gop}) > 1:   # nhiều chỉ số: mỗi chỉ số một màu
        # trục x: nhãn nếu các nhãn khác nhau (vd tháng), còn không thì phương án (vd định dạng lưu)
        x = "nhan" if len(nhans) > 1 else "phuong_an"
        ban_ghi_gop = [{**b, "nhan": b[x], "phuong_an": b["chi_so"]} for b in ban_ghi_gop]
    elif len(nhans) == 1 and len(pas) > 1:
        ban_ghi_gop = [{**b, "nhan": b["phuong_an"], "phuong_an": ""} for b in ban_ghi_gop]
    phuong_an = sorted({b["phuong_an"] for b in ban_ghi_gop})
    if len(phuong_an) > len(MAU):
        raise SystemExit(f"{len(phuong_an)} nhom mau la qua nhieu (toi da {len(MAU)}); hay loc bot --phuong-an.")
    if sap_xep == "gia-tri":
        tong = {}
        for b in ban_ghi_gop:
            tong[b["nhan"]] = tong.get(b["nhan"], 0) + b["gia_tri"]
        nhan_x = sorted(tong, key=tong.get, reverse=True)
    else:
        nhan_x = sorted({b["nhan"] for b in ban_ghi_gop})
    don_vi = ban_ghi_gop[0]["don_vi"]
    bang = {(b["phuong_an"], b["nhan"]): b for b in ban_ghi_gop}

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": TRUC,
                         "axes.labelcolor": CHU_PHU, "xtick.color": CHU_MO, "ytick.color": CHU_MO,
                         "text.color": CHU})
    # các nhóm không trùng nhãn nào (vd OFFL 2025 và NRT 2026) thì vẽ cột giữa, không cần xếp cạnh nhau
    chong_nhau = any(sum((pa, n) in bang for pa in phuong_an) > 1 for n in nhan_x)
    so_cot = len(phuong_an) if chong_nhau else 1
    be_rong = 0.7 / max(1, so_cot)
    rong = max(7.5, min(14, 0.38 * len(nhan_x) * (so_cot if kieu == "cot" else 1) + 3)) if kieu != "ngang" else 8
    cao = max(3.2, 0.42 * len(nhan_x) * so_cot + 1.4) if kieu == "ngang" else 4.2
    fig, ax = plt.subplots(figsize=(rong, cao), dpi=150)
    fig.patch.set_facecolor(NEN)
    ax.set_facecolor(NEN)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    vi_tri = list(range(len(nhan_x)))
    for i, pa in enumerate(phuong_an):
        ys = [bang[(pa, n)]["gia_tri"] if (pa, n) in bang else float("nan") for n in nhan_x]
        es = [bang[(pa, n)]["do_lech"] if (pa, n) in bang else 0 for n in nhan_x]
        nhan_pa = pa or None
        if kieu == "duong":
            ax.plot(vi_tri, ys, color=MAU[i], lw=2, marker="o", ms=4, label=nhan_pa)
            continue
        lech = (i - (len(phuong_an) - 1) / 2) * be_rong if chong_nhau else 0
        xs = [x + lech for x in vi_tri]
        co_sai_so = any(e > 0 for e in es)
        if kieu == "ngang":
            bars = ax.barh(xs, ys, height=be_rong * 0.9, color=MAU[i], label=nhan_pa, edgecolor=NEN, linewidth=1,
                           xerr=es if co_sai_so else None, ecolor=CHU_PHU)
        else:
            bars = ax.bar(xs, ys, width=be_rong * 0.9, color=MAU[i], label=nhan_pa, edgecolor=NEN, linewidth=1,
                          yerr=es if co_sai_so else None, ecolor=CHU_PHU)
        if ghi_gia_tri:
            ax.bar_label(bars, labels=["" if math.isnan(y) else _so_dep(y) for y in ys], padding=2,
                         color=CHU_PHU, fontsize=8)
    if kieu == "ngang":
        ax.set_yticks(vi_tri, nhan_x)
        ax.invert_yaxis()
        ax.xaxis.grid(True, color=LUOI, lw=0.8)
        ax.set_xlabel(truc_y or don_vi)
        if truc_x:
            ax.set_ylabel(truc_x)
    else:
        ax.set_xticks(vi_tri, nhan_x, rotation=45 if len(nhan_x) > 6 else 0, ha="right" if len(nhan_x) > 6 else "center")
        ax.yaxis.grid(True, color=LUOI, lw=0.8)
        ax.set_ylabel(truc_y or don_vi)
        if truc_x:
            ax.set_xlabel(truc_x)
    ax.set_axisbelow(True)
    if log:   # giá trị chênh nhau hàng trăm lần: trục log để cột nhỏ vẫn nhìn thấy
        (ax.set_xscale if kieu == "ngang" else ax.set_yscale)("log")
    if not log and all(float(b["gia_tri"]).is_integer() for b in ban_ghi_gop):  # đếm file, đếm dòng: trục chỉ có số nguyên
        from matplotlib.ticker import MaxNLocator
        (ax.xaxis if kieu == "ngang" else ax.yaxis).set_major_locator(MaxNLocator(integer=True))
    if len(phuong_an) > 1:
        # chú giải nằm trên khung vẽ, góc phải: không bao giờ che cột
        ax.legend(frameon=False, fontsize=8.5, labelcolor=CHU_PHU, loc="lower left", bbox_to_anchor=(0, 1.0),
                  ncol=len(phuong_an), borderaxespad=0.3, handlelength=1.2)
    if tieu_de:   # có chú giải thì đẩy tiêu đề lên một dòng để chú giải nằm ngay dưới
        ax.set_title(tieu_de, loc="left", fontsize=11.5, color=CHU, pad=30 if len(phuong_an) > 1 else 12)
    if chu_thich:
        fig.text(0.01, 0.01, chu_thich, fontsize=7.5, color=CHU_MO, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.04 if chu_thich else 0, 1, 1))
    ra = Path(ra)
    ra.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ra, facecolor=NEN)
    plt.close(fig)
    return ra


# ---------- dòng lệnh ----------
def _bo_loc(a):
    def tach(v):
        return v.split(",") if v and "," in v else v
    return {"giai_doan": a.giai_doan, "thi_nghiem": a.thi_nghiem, "chi_so": tach(a.chi_so),
            "phuong_an": tach(a.phuong_an), "nhan": tach(getattr(a, "nhan", None))}


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Ghi / xem / ve so do do an (metrics/so_do.jsonl)")
    ap.add_argument("--file", help="file so do (mac dinh metrics/so_do.jsonl hoac bien SO_DO_FILE)")
    sub = ap.add_subparsers(dest="lenh", required=True)

    g = sub.add_parser("ghi", help="ghi mot so do")
    g.add_argument("--giai-doan", required=True)
    g.add_argument("--thi-nghiem", required=True)
    g.add_argument("--chi-so", required=True)
    g.add_argument("--gia-tri", required=True, type=float)
    g.add_argument("--don-vi", default="")
    g.add_argument("--phuong-an", default="")
    g.add_argument("--nhan", default="")
    g.add_argument("--ghi-chu", default="")

    for ten in ("xem", "ve"):
        p = sub.add_parser(ten)
        p.add_argument("--giai-doan")
        p.add_argument("--thi-nghiem")
        p.add_argument("--chi-so", required=(ten == "ve"), help="nhieu chi so: cach nhau dau phay")
        p.add_argument("--phuong-an", help="nhieu phuong an: cach nhau dau phay")
        p.add_argument("--nhan")
        p.add_argument("--gop", choices=["moi-nhat", "tat-ca"], default="moi-nhat")
    v = sub.choices["ve"]
    v.add_argument("--ra", required=True, help="duong dan file PNG")
    v.add_argument("--kieu", choices=["cot", "ngang", "duong"], default="cot")
    v.add_argument("--tieu-de", default="")
    v.add_argument("--truc-x", default="")
    v.add_argument("--truc-y", default="")
    v.add_argument("--chu-thich", default="", help="dong nguon/ghi chu nho o chan hinh")
    v.add_argument("--ghi-gia-tri", action="store_true", help="ghi so tren tung cot (chi nen dung khi it cot)")
    v.add_argument("--sap-xep", choices=["nhan", "gia-tri"], default="nhan")
    v.add_argument("--log", action="store_true", help="truc gia tri theo thang log")

    x = sub.add_parser("xuat-csv", help="xuat toan bo so do ra CSV (UTF-8 co BOM de Excel doc dung dau)")
    x.add_argument("--ra", default=str(GOC / "metrics" / "so_do.csv"))

    a = ap.parse_args(argv)
    if a.lenh == "ghi":
        bg = ghi(a.giai_doan, a.thi_nghiem, a.chi_so, a.gia_tri, a.don_vi, a.phuong_an, a.nhan, a.ghi_chu, a.file)
        print(json.dumps(bg, ensure_ascii=False))
    elif a.lenh == "xem":
        rows = gop(doc(a.file, **_bo_loc(a)), a.gop)
        rows.sort(key=lambda r: tuple(r[k] for k in KHOA))
        print(f"{'gd':<3} {'thi_nghiem':<26} {'phuong_an':<16} {'chi_so':<24} {'nhan':<12} {'gia_tri':>14} don_vi  lan")
        for r in rows:
            print(f"{r['giai_doan']:<3} {r['thi_nghiem'][:26]:<26} {r['phuong_an'][:16]:<16} {r['chi_so'][:24]:<24} "
                  f"{r['nhan'][:12]:<12} {r['gia_tri']:>14.4g} {r['don_vi']:<7} {r['so_lan']}")
        print(f"({len(rows)} dong)")
    elif a.lenh == "ve":
        rows = gop(doc(a.file, **_bo_loc(a)), a.gop)
        out = ve(rows, a.ra, a.kieu, a.tieu_de, a.truc_x, a.truc_y, a.ghi_gia_tri, a.sap_xep, a.chu_thich, a.log)
        print(f"Da ve {out}")
    elif a.lenh == "xuat-csv":
        rows = doc(a.file)
        with open(a.ra, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=TRUONG, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        print(f"Da xuat {len(rows)} dong -> {a.ra}")


if __name__ == "__main__":
    main()
