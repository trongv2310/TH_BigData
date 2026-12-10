"""
Tải điểm cháy NASA FIRMS theo năm cho Việt Nam (file công khai, không cần MAP_KEY) vào data/raw/firms/.
Nguồn: https://firms.modaps.eosdis.nasa.gov/data/country/<nguon>/<nam>/<nguon>_<nam>_Vietnam.csv
    python pipeline/thu_thap/tai_firms.py                       # 2024, 2025; viirs-snpp, viirs-jpss1, modis
    python pipeline/thu_thap/tai_firms.py --nguon viirs-jpss2   # thử thêm NOAA-21
"""
import argparse
import csv
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chung import RAW, ghi, kiem_tra_dia, phien, tai_file  # noqa: E402

URL = "https://firms.modaps.eosdis.nasa.gov/data/country/{s}/{y}/{s}_{y}_Vietnam.csv"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--nam", nargs="*", type=int, default=[2024, 2025])
    ap.add_argument("--nguon", nargs="*", default=["viirs-snpp", "viirs-jpss1", "modis"])
    a = ap.parse_args()
    kiem_tra_dia()
    s = phien(xac_thuc=False)
    print(f"{'nguon':<12} {'nam':<5} {'MB':>6} {'dong':>8} {'ngay dau':<11} {'ngay cuoi':<11} {'giay':>6}")
    for nguon in a.nguon:
        for nam in a.nam:
            dich = RAW / "firms" / f"{nguon}_{nam}_Vietnam.csv"
            t0 = time.time()
            try:
                b, _ = tai_file(s, URL.format(s=nguon, y=nam), dich, so_lan=3)
            except RuntimeError as e:
                print(f"{nguon:<12} {nam:<5} KHONG TAI DUOC: {e}")
                ghi("02", "tai_firms", "tai_that_bai", 1, "file", phuong_an=nguon, nhan=str(nam), ghi_chu=str(e)[:120])
                continue
            giay = time.time() - t0
            with open(dich, encoding="utf-8", newline="") as f:
                rd = csv.DictReader(f)
                ngays = [r["acq_date"] for r in rd]
            print(f"{nguon:<12} {nam:<5} {b / 2**20:>6.1f} {len(ngays):>8,} {min(ngays):<11} {max(ngays):<11} {giay:>6.1f}")
            ghi("02", "tai_firms", "so_dong", len(ngays), "diem chay", phuong_an=nguon, nhan=str(nam),
                ghi_chu=f"{min(ngays)} -> {max(ngays)}; cot: {', '.join(rd.fieldnames)}")
            ghi("02", "tai_firms", "dung_luong", round(b / 2**20, 2), "MB", phuong_an=nguon, nhan=str(nam))
            ghi("02", "tai_firms", "so_ngay_co_diem_chay", len(set(ngays)), "ngay", phuong_an=nguon, nhan=str(nam))


if __name__ == "__main__":
    main()
