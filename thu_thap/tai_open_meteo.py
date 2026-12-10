"""
Tải Open-Meteo theo điểm lưới trên đất liền Việt Nam (mặt nạ từ ranh giới GADM, data/raw/ranh_gioi/).
  thoi_tiet: API lịch sử (ERA5), theo giờ: nhiệt độ, ẩm, mưa, áp suất mặt đất, mây, gió 10 m
  cams:      API chất lượng không khí, CO mô hình CAMS theo giờ (μg/m³), chỉ để so với vệ tinh

Điểm lưới là tâm ô vuông `buoc` độ, gốc lưới (102,1; 8,2) giống lưới CO, nên một ô 0,5° chứa đúng 5×5 ô CO 0,1°.
Lấy ô có ít nhất 20% diện tích là đất liền VN (--ty-le-dat). File về data/raw/open_meteo/<loai>_<buoc>/<ma_diem>.json, mỗi điểm một file.

Bản miễn phí: 600 lượt/phút, 5.000/giờ, 10.000/ngày; một yêu cầu 1 điểm × N ngày × V biến được tính
max(1, V/10) × max(1, N/14) lượt. Script tự giãn nhịp theo sổ data/raw/open_meteo/luot_goi.jsonl.

    python pipeline/thu_thap/tai_open_meteo.py --loai thoi_tiet --buoc 0.5
    python pipeline/thu_thap/tai_open_meteo.py --loai cams --buoc 1.0
    python pipeline/thu_thap/tai_open_meteo.py --loai thoi_tiet --buoc 0.25 --tu 2024-03-01 --den 2024-03-31   # thí nghiệm 1 tháng
    python pipeline/thu_thap/tai_open_meteo.py --chi-dem --buoc 0.25           # chỉ đếm điểm, không tải
"""
import argparse
import csv
import datetime as dt
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chung import RAW, VN, ghi, kiem_tra_dia, phien  # noqa: E402

THU_MUC = RAW / "open_meteo"
SO_GOI = THU_MUC / "luot_goi.jsonl"
API = {
    "thoi_tiet": ("https://archive-api.open-meteo.com/v1/archive",
                  "temperature_2m,relative_humidity_2m,precipitation,surface_pressure,cloud_cover,wind_speed_10m,wind_direction_10m"),
    "cams": ("https://air-quality-api.open-meteo.com/v1/air-quality", "carbon_monoxide"),
}
GIOI_HAN = {60: 550, 3600: 4800, 86400: 9500}  # chừa lề dưới mức 600 / 5.000 / 10.000


def diem_luoi(buoc, ty_le_dat=0.2):
    from shapely.geometry import box, shape
    from shapely.ops import unary_union
    gj = json.loads((RAW / "ranh_gioi" / "gadm41_VNM_0.json").read_text(encoding="utf-8"))
    vn = unary_union([shape(f["geometry"]) for f in gj["features"]])
    ra = []
    for i in range(math.ceil((VN["lon_max"] - VN["lon_min"]) / buoc - 1e-9)):
        for j in range(math.ceil((VN["lat_max"] - VN["lat_min"]) / buoc - 1e-9)):
            x0, y0 = VN["lon_min"] + i * buoc, VN["lat_min"] + j * buoc
            o = box(x0, y0, x0 + buoc, y0 + buoc)
            if vn.intersection(o).area >= ty_le_dat * o.area:   # bỏ ô chỉ chạm mép biển, đảo nhỏ: tiết kiệm lượt gọi
                ra.append({"ma": f"o{i:03d}_{j:03d}", "o_lon": i, "o_lat": j,
                           "lat": round(y0 + buoc / 2, 4), "lon": round(x0 + buoc / 2, 4)})
    return ra


def doc_so_goi():
    if not SO_GOI.exists():
        return []
    return [json.loads(d) for d in SO_GOI.read_text(encoding="utf-8").splitlines() if d.strip()]


def cho_han_muc(so_goi, can):
    """Chờ tới khi gọi thêm `can` lượt vẫn dưới cả 3 giới hạn. Hết hạn mức ngày thì dừng."""
    while True:
        bay_gio = time.time()
        vuot = None
        for cua_so, han in GIOI_HAN.items():
            dung = sum(g["luot"] for g in so_goi if bay_gio - g["t"] < cua_so)
            if dung + can > han:
                vuot = (cua_so, dung)
        if vuot is None:
            return
        if vuot[0] == 86400:
            sys.exit(f"!! Da dung {vuot[1]:.0f} luot trong 24 gio, chay lai sau.")
        cho = 15 if vuot[0] == 60 else 120
        print(f"    cho han muc ({vuot[1]:.0f} luot / {vuot[0]} s), nghi {cho}s", flush=True)
        time.sleep(cho)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--loai", choices=list(API), default="thoi_tiet")
    ap.add_argument("--buoc", type=float, default=0.5)
    ap.add_argument("--tu", default="2024-01-01")
    ap.add_argument("--den", default="2025-12-31")
    ap.add_argument("--diem-moi-lan", type=int, default=4)
    ap.add_argument("--chi-dem", action="store_true")
    ap.add_argument("--ty-le-dat", type=float, default=0.2)
    a = ap.parse_args()
    diem = diem_luoi(a.buoc, a.ty_le_dat)
    print(f"Luoi {a.buoc} do: {len(diem)} diem (o co >= {a.ty_le_dat:.0%} dien tich la dat lien VN)")
    if a.chi_dem:
        return
    kiem_tra_dia()
    nhan_kq = f"{a.tu}_{a.den}"
    thu_muc = THU_MUC / f"{a.loai}_{a.buoc:g}" / nhan_kq
    thu_muc.mkdir(parents=True, exist_ok=True)
    with open(thu_muc.parent / "diem_luoi.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(diem[0]))
        w.writeheader()
        w.writerows(diem)
    url, bien = API[a.loai]
    so_ngay = (dt.date.fromisoformat(a.den) - dt.date.fromisoformat(a.tu)).days + 1
    trong_so = max(1, len(bien.split(",")) / 10) * max(1, so_ngay / 14)
    con = [d for d in diem if not (thu_muc / f"{d['ma']}.json").exists()]
    print(f"{len(con)} diem chua tai; moi diem ~{trong_so:.1f} luot; tong ~{trong_so * len(con):,.0f} luot", flush=True)
    s = phien(xac_thuc=False)
    so_goi, loi_429, t0, tong_byte, tong_dong = doc_so_goi(), 0, time.time(), 0, 0
    for k in range(0, len(con), a.diem_moi_lan):
        cum = con[k:k + a.diem_moi_lan]
        can = trong_so * len(cum)
        cho_han_muc(so_goi, can)
        ts = {"latitude": ",".join(str(d["lat"]) for d in cum), "longitude": ",".join(str(d["lon"]) for d in cum),
              "hourly": bien, "start_date": a.tu, "end_date": a.den, "timezone": "GMT"}
        if a.loai == "thoi_tiet":
            ts["wind_speed_unit"] = "ms"
        for lan in range(6):
            r = s.get(url, params=ts, timeout=300)
            if r.status_code != 429:
                break
            loi_429 += 1
            ly_do = r.json().get("reason", "") if r.headers.get("content-type", "").startswith("application/json") else ""
            print(f"    429: {ly_do[:80]}", flush=True)
            if "Daily" in ly_do:
                sys.exit("!! Het han muc ngay cua Open-Meteo, chay lai ngay mai (diem da tai duoc giu nguyen).")
            time.sleep(65 if "Minutely" in ly_do else 600)
        r.raise_for_status()
        bg = {"t": time.time(), "luot": can, "loai": a.loai, "so_diem": len(cum)}
        so_goi.append(bg)
        with open(SO_GOI, "a", encoding="utf-8") as f:
            f.write(json.dumps(bg) + "\n")
        kq = r.json()
        kq = kq if isinstance(kq, list) else [kq]
        for d, k_d in zip(cum, kq):
            k_d["diem_luoi"] = d
            noi_dung = json.dumps(k_d, ensure_ascii=False, separators=(",", ":"))
            (thu_muc / f"{d['ma']}.json").write_text(noi_dung, encoding="utf-8")
            tong_byte += len(noi_dung.encode())
            tong_dong += len(k_d["hourly"]["time"])
        print(f"  {k + len(cum)}/{len(con)} diem ({time.time() - t0:.0f}s)", flush=True)
    giay = time.time() - t0
    pa = f"{a.loai}_{a.buoc:g}"
    print(f"Xong: {len(con)} diem, {tong_dong:,} dong, {tong_byte / 2**20:.1f} MB, {giay:.0f}s, {loi_429} loi 429")
    if con:
        ghi("02", "tai_open_meteo", "so_diem", len(diem), "diem", phuong_an=pa, nhan=nhan_kq)
        ghi("02", "tai_open_meteo", "so_dong", tong_dong, "dong", phuong_an=pa, nhan=nhan_kq, ghi_chu="diem x gio (lan tai nay)")
        ghi("02", "tai_open_meteo", "dung_luong", round(tong_byte / 2**20, 2), "MB", phuong_an=pa, nhan=nhan_kq)
        ghi("02", "tai_open_meteo", "thoi_gian_tai", round(giay, 1), "s", phuong_an=pa, nhan=nhan_kq)
        ghi("02", "tai_open_meteo", "luot_goi_uoc_tinh", round(trong_so * len(con)), "luot", phuong_an=pa, nhan=nhan_kq)
        ghi("02", "tai_open_meteo", "so_loi_429", loi_429, "lan", phuong_an=pa, nhan=nhan_kq)


if __name__ == "__main__":
    main()
