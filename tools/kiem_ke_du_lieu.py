"""
Kiểm kê dữ liệu thô đang có trên máy và ghi số đo vào metrics/so_do.jsonl (giai đoạn 00 nếu không đổi).

Quét:
  - Sentinel-5P CO (.nc): data_check/samples/** (mẫu khảo sát 30/11) và data/raw/s5p/** (dữ liệu tải ở giai đoạn 02)
  - FIRMS (.csv):        data/raw/firms/**
  - Open-Meteo (.json):  data/raw/open_meteo/**
Chỉ đọc, không sửa hay xoá file nào.

    python pipeline/tools/kiem_ke_du_lieu.py                  # đếm file, dung lượng, phân bố theo ngày/tháng
    python pipeline/tools/kiem_ke_du_lieu.py --soi-diem-anh   # thêm: đếm điểm ảnh CO trong khung VN (cần h5py, numpy)
    python pipeline/tools/kiem_ke_du_lieu.py --khong-ghi      # chỉ in, không ghi số đo
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ghi_so_do import GOC, ghi  # noqa: E402

VN = dict(lon_min=102.1, lat_min=8.2, lon_max=109.5, lat_max=23.4)  # giống data_check và slide 6
S5P_TEN = re.compile(r"S5P_(OFFL|RPRO|NRTI)_L2_+CO_+(\d{8})T(\d{6})_(\d{8})T(\d{6})_(\d{5})_")
NGUON = {
    "s5p_offl": "Sentinel-5P CO lịch sử (OFFL, đã cắt khung VN)",
    "s5p_nrt": "Sentinel-5P CO gần thực (NRTI, nguyên file 5 phút)",
    "firms": "NASA FIRMS điểm cháy (CSV)",
    "open_meteo": "Open-Meteo thời tiết / CO mô hình (JSON)",
}


def quet(chi_raw=False):
    """Trả về list dict: nguon, path, bytes, ngay (YYYY-MM-DD hoặc ''), thang, quy_dao."""
    files = []
    thu_muc = [GOC / "data" / "raw" / "s5p"] if chi_raw else [GOC / "data_check" / "samples", GOC / "data" / "raw" / "s5p"]
    for goc in thu_muc:
        for p in sorted(goc.rglob("*.nc")) if goc.exists() else []:
            m = S5P_TEN.search(p.name)
            if not m:
                print(f"! khong doc duoc ten file: {p.name}", file=sys.stderr)
                continue
            loai, d = m.group(1), m.group(2)
            ngay = f"{d[:4]}-{d[4:6]}-{d[6:]}"
            files.append({"nguon": "s5p_nrt" if loai == "NRTI" else "s5p_offl", "path": p,
                          "bytes": p.stat().st_size, "ngay": ngay, "thang": ngay[:7], "quy_dao": int(m.group(6))})
    for nguon, mau in (("firms", "*.csv"), ("open_meteo", "*.json")):
        goc = GOC / "data" / "raw" / nguon
        for p in sorted(goc.rglob(mau)) if goc.exists() else []:
            files.append({"nguon": nguon, "path": p, "bytes": p.stat().st_size, "ngay": "", "thang": "", "quy_dao": 0})
    return files


def dem_diem_anh(path):
    """Đếm điểm ảnh trong khung VN / có giá trị CO / qa > 0,5 (cùng cách tính với data_check/check_co_pixels.py)."""
    import h5py
    import numpy as np
    with h5py.File(path, "r") as h:
        p = h["PRODUCT"]
        co = p["carbonmonoxide_total_column"][...].squeeze().astype("f8")
        he_so = np.ravel(p["qa_value"].attrs.get("scale_factor", 1.0))[0]  # thuộc tính là mảng 1 phần tử
        qa = p["qa_value"][...].squeeze().astype("f8") * float(he_so)
        la, lo = p["latitude"][...].squeeze(), p["longitude"][...].squeeze()
    trong = (la >= VN["lat_min"]) & (la <= VN["lat_max"]) & (lo >= VN["lon_min"]) & (lo <= VN["lon_max"])
    co_gt = trong & np.isfinite(co) & (co < 9e36)
    tot = co_gt & (qa > 0.5)
    return int(trong.sum()), int(co_gt.sum()), int(tot.sum()), float(co[tot].mean()) if tot.any() else float("nan")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--giai-doan", default="00")
    ap.add_argument("--soi-diem-anh", action="store_true")
    ap.add_argument("--khong-ghi", action="store_true")
    ap.add_argument("--chi-raw", action="store_true", help="chi quet data/raw (bo mau khao sat data_check)")
    ap.add_argument("--thi-nghiem", default="kiem_ke_du_lieu")
    a = ap.parse_args()
    files = quet(a.chi_raw)
    tn = a.thi_nghiem
    so_do = []

    def them(chi_so, gia_tri, don_vi, phuong_an="", nhan="", ghi_chu=""):
        so_do.append(dict(chi_so=chi_so, gia_tri=gia_tri, don_vi=don_vi, phuong_an=phuong_an, nhan=nhan,
                          ghi_chu=ghi_chu))

    print(f"Goc do an: {GOC}\n")
    print(f"{'nguon':<12} {'so file':>8} {'MB':>9} {'so ngay':>8}  khoang thoi gian")
    for nguon, mo_ta in NGUON.items():
        ds = [f for f in files if f["nguon"] == nguon]
        mb = sum(f["bytes"] for f in ds) / 2**20
        ngays = sorted({f["ngay"] for f in ds if f["ngay"]})
        khoang = f"{ngays[0]} -> {ngays[-1]}" if ngays else ("chua co" if not ds else "khong ro ngay")
        print(f"{nguon:<12} {len(ds):>8} {mb:>9.1f} {len(ngays):>8}  {khoang}")
        them("so_file_theo_nguon", len(ds), "file", nhan=nguon, ghi_chu=f"{mo_ta}; {khoang}")
        them("dung_luong_theo_nguon", round(mb, 2), "MB", nhan=nguon, ghi_chu=mo_ta)
        them("so_ngay_co_du_lieu", len(ngays), "ngay", nhan=nguon, ghi_chu=khoang)
        by_ngay, by_thang = defaultdict(list), defaultdict(list)
        for f in ds:
            if f["ngay"]:
                by_ngay[f["ngay"]].append(f)
                by_thang[f["thang"]].append(f)
        for ngay, fs in sorted(by_ngay.items()):
            them("so_file_theo_ngay", len(fs), "file", phuong_an=nguon, nhan=ngay)
            them("dung_luong_theo_ngay", round(sum(f["bytes"] for f in fs) / 2**20, 2), "MB", phuong_an=nguon, nhan=ngay)
        for thang, fs in sorted(by_thang.items()):
            them("so_file_theo_thang", len(fs), "file", phuong_an=nguon, nhan=thang)
            them("dung_luong_theo_thang", round(sum(f["bytes"] for f in fs) / 2**20, 2), "MB", phuong_an=nguon, nhan=thang)
        s5p = [f for f in ds if nguon.startswith("s5p")]
        if s5p:
            them("dung_luong_tb_moi_file", round(mb / len(s5p), 2), "MB", nhan=nguon)
            them("so_quy_dao", len({f["quy_dao"] for f in s5p}), "quy dao", nhan=nguon)

    if a.soi_diem_anh:
        print("\nDiem anh CO trong khung VN (cong cac file cung ngay):")
        print(f"{'nguon':<10} {'ngay':<11} {'trong khung':>12} {'co gia tri':>11} {'qa>0,5':>8} {'%':>5} {'CO TB':>8}")
        theo_ngay = defaultdict(lambda: [0, 0, 0, 0.0])
        for f in files:
            if not f["nguon"].startswith("s5p"):
                continue
            trong, co_gt, tot, tb = dem_diem_anh(f["path"])
            t = theo_ngay[(f["nguon"], f["ngay"])]
            t[0] += trong
            t[1] += co_gt
            t[2] += tot
            if tot:
                t[3] += tb * tot
        for (nguon, ngay), (trong, co_gt, tot, tong_co) in sorted(theo_ngay.items()):
            pct = 100 * tot / max(trong, 1)
            co_tb = tong_co / tot if tot else float("nan")
            print(f"{nguon:<10} {ngay:<11} {trong:>12,} {co_gt:>11,} {tot:>8,} {pct:>5.0f} {co_tb:>8.4f}")
            them("diem_anh_trong_khung", trong, "diem anh", phuong_an=nguon, nhan=ngay)
            them("diem_anh_co_gia_tri", co_gt, "diem anh", phuong_an=nguon, nhan=ngay)
            them("diem_anh_qa_tren_0_5", tot, "diem anh", phuong_an=nguon, nhan=ngay)
            them("ti_le_dung_duoc", round(pct, 1), "%", phuong_an=nguon, nhan=ngay, ghi_chu="qa > 0,5 / diem trong khung")
            if tot:
                them("co_trung_binh", round(co_tb, 5), "mol/m2", phuong_an=nguon, nhan=ngay, ghi_chu="chi diem qa > 0,5")

    if not a.khong_ghi:
        for s in so_do:
            ghi(a.giai_doan, tn, **s)
        print(f"\n=> Da ghi {len(so_do)} so do (giai doan {a.giai_doan}, thi nghiem {tn}) vao metrics/so_do.jsonl")


if __name__ == "__main__":
    main()
