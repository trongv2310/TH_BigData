"""
Đo thử: bảng CO lấy từ các file .nc mẫu chiếm bao nhiêu byte mỗi dòng nếu lưu CSV / CSV gzip / Parquet (các kiểu nén).
Mục đích: có căn cứ ước lượng dung lượng cho kế hoạch (docs/KE_HOACH.md), CHƯA phải thí nghiệm chính thức
(thí nghiệm chính thức chạy bằng Spark trên HDFS ở giai đoạn 03).

Bảng dùng đúng lược đồ dự kiến của bảng s5p_co: mỗi dòng một điểm ảnh trong khung VN có giá trị CO (giữ cả qa để lọc sau).
File đo được ghi vào thư mục tạm rồi xoá; chỉ số đo được ghi vào metrics/so_do.jsonl.

    python pipeline/tools/uoc_luong_kich_thuoc.py                    # dùng data_check/samples/offl_*
    python pipeline/tools/uoc_luong_kich_thuoc.py --khong-ghi
Cần: h5py, numpy, pyarrow.
"""
import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import h5py
import numpy as np
import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ghi_so_do import GOC, ghi  # noqa: E402
from kiem_ke_du_lieu import S5P_TEN, VN  # noqa: E402

FILL = 9e36


def doc_bang(path):
    """Đọc 1 file .nc -> pyarrow.Table theo lược đồ s5p_co (chỉ điểm trong khung VN và có giá trị CO)."""
    with h5py.File(path, "r") as h:
        p = h["PRODUCT"]
        co = p["carbonmonoxide_total_column"][0]
        lat, lon = p["latitude"][0], p["longitude"][0]
        he_so = float(np.ravel(p["qa_value"].attrs.get("scale_factor", 1.0))[0])
        qa = p["qa_value"][0].astype("f4") * np.float32(he_so)
        sai_so = p["carbonmonoxide_total_column_precision"][0]
        u = p["SUPPORT_DATA/INPUT_DATA/eastward_wind"][0]
        v = p["SUPPORT_DATA/INPUT_DATA/northward_wind"][0]
        t = np.array([s.decode()[:23] for s in p["time_utc"][0]], dtype="datetime64[ms]")
    t2 = np.broadcast_to(t[:, None], co.shape)
    ok = ((lat >= VN["lat_min"]) & (lat <= VN["lat_max"]) & (lon >= VN["lon_min"]) & (lon <= VN["lon_max"])
          & np.isfinite(co) & (co < FILL))
    quy_dao = int(S5P_TEN.search(path.name).group(6))
    return pa.table({
        "thoi_gian_utc": pa.array(t2[ok], pa.timestamp("ms", tz="UTC")),
        "quy_dao": pa.array(np.full(ok.sum(), quy_dao, dtype="i4")),
        "lat": lat[ok].astype("f4"), "lon": lon[ok].astype("f4"),
        "co": co[ok].astype("f4"), "co_sai_so": sai_so[ok].astype("f4"), "qa": qa[ok],
        "gio_u": u[ok].astype("f4"), "gio_v": v[ok].astype("f4"),
    })


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--giai-doan", default="00")
    ap.add_argument("--khong-ghi", action="store_true")
    a = ap.parse_args()
    files = sorted((GOC / "data_check" / "samples").glob("offl_*/*.nc"))
    bang = pa.concat_tables([doc_bang(f) for f in files])
    so_ngay = len({f.parent.name for f in files})
    n = bang.num_rows
    print(f"{len(files)} file OFFL, {so_ngay} ngay -> {n:,} dong ({n / so_ngay:,.0f} dong/ngay), {bang.num_columns} cot")

    tam = Path(tempfile.mkdtemp(prefix="uoc_luong_"))
    kq = {}
    try:
        pacsv.write_csv(bang, tam / "bang.csv")
        kq["csv"] = (tam / "bang.csv").stat().st_size
        with pa.CompressedOutputStream(str(tam / "bang.csv.gz"), "gzip") as out:
            pacsv.write_csv(bang, out)
        kq["csv_gzip"] = (tam / "bang.csv.gz").stat().st_size
        for nen in ("none", "snappy", "gzip", "zstd"):
            f = tam / f"bang_{nen}.parquet"
            pq.write_table(bang, f, compression=nen)
            kq[f"parquet_{nen}"] = f.stat().st_size
    finally:
        shutil.rmtree(tam, ignore_errors=True)

    print(f"\n{'dinh dang':<16} {'MB':>8} {'byte/dong':>10} {'CSV / dang nay':>15}")
    for ten, b in kq.items():
        print(f"{ten:<16} {b / 2**20:>8.2f} {b / n:>10.1f} {kq['csv'] / b:>15.2f}")
    if not a.khong_ghi:
        nhan = f"{so_ngay}_ngay_mau_2025"
        ghi(a.giai_doan, "uoc_luong_kich_thuoc", "so_dong", n, "dong", nhan=nhan,
            ghi_chu="diem anh trong khung VN co gia tri CO, 9 cot (luoc do s5p_co du kien)")
        ghi(a.giai_doan, "uoc_luong_kich_thuoc", "so_dong_tb_moi_ngay", round(n / so_ngay), "dong/ngay", nhan=nhan)
        for ten, b in kq.items():
            ghi(a.giai_doan, "uoc_luong_kich_thuoc", "dung_luong", round(b / 2**20, 3), "MB", phuong_an=ten, nhan=nhan,
                ghi_chu="pyarrow 1 file, chua phai Spark/HDFS")
            ghi(a.giai_doan, "uoc_luong_kich_thuoc", "byte_moi_dong", round(b / n, 2), "B/dong", phuong_an=ten, nhan=nhan)
        print("\n=> Da ghi so do vao metrics/so_do.jsonl")


if __name__ == "__main__":
    main()
