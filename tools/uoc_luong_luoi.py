"""
Đo thử: gộp điểm ảnh CO dùng được (qa > 0,5) của các ngày mẫu về lưới ô vuông 0,05° / 0,1° / 0,25°
thì mỗi ngày có bao nhiêu ô có dữ liệu và mỗi ô trung bình mấy điểm ảnh.
Mục đích: có căn cứ chọn độ phân giải lưới (docs/KE_HOACH.md, giai đoạn 04) và ước lượng số dòng bảng ô–ngày.
Thí nghiệm chính thức làm lại bằng Spark trên toàn bộ 2 năm ở giai đoạn 04.

    python pipeline/tools/uoc_luong_luoi.py
Cần: h5py, numpy, pyarrow (dùng lại hàm đọc của uoc_luong_kich_thuoc.py).
"""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ghi_so_do import GOC, ghi  # noqa: E402
from kiem_ke_du_lieu import VN  # noqa: E402
from uoc_luong_kich_thuoc import doc_bang  # noqa: E402

DO_PHAN_GIAI = (0.05, 0.1, 0.25)
SO_NGAY_2_NAM = 731  # 2024 (nhuận) + 2025


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--giai-doan", default="00")
    ap.add_argument("--khong-ghi", action="store_true")
    a = ap.parse_args()
    theo_ngay = defaultdict(list)
    for f in sorted((GOC / "data_check" / "samples").glob("offl_*/*.nc")):
        theo_ngay[f.parent.name[5:]].append(doc_bang(f))
    print(f"{len(theo_ngay)} ngay mau\n")
    print(f"{'luoi':>6} {'o trong khung':>14} {'o co du lieu/ngay':>18} {'diem anh/o':>11} {'o chi 1 diem':>13} "
          f"{'uoc luong o-ngay 2 nam':>23}")
    for r in DO_PHAN_GIAI:
        tong_o_khung = (round((VN["lon_max"] - VN["lon_min"]) / r) * round((VN["lat_max"] - VN["lat_min"]) / r))
        so_o, diem_moi_o, mot_diem = [], [], []
        for bangs in theo_ngay.values():
            lat = np.concatenate([b.column("lat").to_numpy() for b in bangs])
            lon = np.concatenate([b.column("lon").to_numpy() for b in bangs])
            qa = np.concatenate([b.column("qa").to_numpy() for b in bangs])
            tot = qa > 0.5
            if not tot.any():
                continue
            i = np.floor((lat[tot] - VN["lat_min"]) / r).astype(int)
            j = np.floor((lon[tot] - VN["lon_min"]) / r).astype(int)
            _, dem = np.unique(i * 100000 + j, return_counts=True)
            so_o.append(len(dem))
            diem_moi_o.append(dem.mean())
            mot_diem.append(100 * (dem == 1).mean())
        o_tb = float(np.mean(so_o))
        uoc = o_tb * SO_NGAY_2_NAM
        print(f"{r:>6} {tong_o_khung:>14,} {o_tb:>18,.0f} {np.mean(diem_moi_o):>11.1f} {np.mean(mot_diem):>12.0f}% "
              f"{uoc:>23,.0f}")
        if not a.khong_ghi:
            pa = f"luoi_{r:g}".replace(".", "_")
            nhan = f"{len(theo_ngay)}_ngay_mau_2025"
            ghi(a.giai_doan, "uoc_luong_luoi", "so_o_trong_khung", tong_o_khung, "o", phuong_an=pa, nhan=nhan)
            ghi(a.giai_doan, "uoc_luong_luoi", "so_o_co_du_lieu_tb_ngay", round(o_tb), "o", phuong_an=pa, nhan=nhan,
                ghi_chu="o co it nhat 1 diem anh qa > 0,5")
            ghi(a.giai_doan, "uoc_luong_luoi", "diem_anh_tb_moi_o", round(float(np.mean(diem_moi_o)), 2), "diem anh",
                phuong_an=pa, nhan=nhan)
            ghi(a.giai_doan, "uoc_luong_luoi", "ti_le_o_chi_1_diem", round(float(np.mean(mot_diem)), 1), "%",
                phuong_an=pa, nhan=nhan, ghi_chu="o chi co 1 diem anh -> trung binh o do nhieu nhat")
            ghi(a.giai_doan, "uoc_luong_luoi", "uoc_luong_dong_o_ngay_2_nam", round(uoc), "dong", phuong_an=pa,
                nhan=nhan, ghi_chu=f"so o co du lieu TB/ngay x {SO_NGAY_2_NAM} ngay")
    if not a.khong_ghi:
        print("\n=> Da ghi so do vao metrics/so_do.jsonl")


if __name__ == "__main__":
    main()
