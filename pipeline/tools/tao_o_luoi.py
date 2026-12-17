"""
Dựng bảng ô lưới 0,1° (GĐ04): mỗi ô trong khung VN có tỉ lệ diện tích đất liền VN, tỉnh chiếm phần lớn ô,
vùng kinh tế - xã hội và vùng trọng tâm của đồ án (Tây Bắc, Hà Nội, TP.HCM, ĐBSCL).
Ranh giới: GADM 4.1 (data/raw/ranh_gioi/), 63 tỉnh, tức trước khi sáp nhập còn 34 tỉnh (01/07/2025); dữ liệu đồ án là 2024-2025.
Ra: data/raw/ranh_gioi/o_luoi_0.1.csv (o_lat, o_lon, lat_tam, lon_tam, ty_le_dat_vn, tinh, vung, vung_trong_tam)

    python pipeline/tools/tao_o_luoi.py
"""
import csv
import json
import math
import sys
from pathlib import Path

from shapely.geometry import box, shape
from shapely.ops import unary_union
from shapely.strtree import STRtree

GOC = Path(__file__).resolve().parents[2]
RG = GOC / "data" / "raw" / "ranh_gioi"
VN = dict(lon_min=102.1, lat_min=8.2, lon_max=109.5, lat_max=23.4)
BUOC = 0.1
VUNG = {
    "Trung du và miền núi phía Bắc": "HaGiang CaoBang BacKan TuyenQuang LaoCai YenBai ThaiNguyen LangSon BacGiang PhuTho "
                                      "DienBien LaiChau SonLa HoaBinh",
    "Đồng bằng sông Hồng": "HaNoi VinhPhuc BacNinh QuangNinh HaiDuong HaiPhong HungYen ThaiBinh HaNam NamDinh NinhBinh",
    "Bắc Trung Bộ và duyên hải miền Trung": "ThanhHoa NgheAn HaTinh QuangBinh QuangTri ThuaThienHue DaNang QuangNam "
                                            "QuangNgai BinhDinh PhuYen KhanhHoa NinhThuan BinhThuan",
    "Tây Nguyên": "KonTum GiaLai DakLak DakNong LamDong",
    "Đông Nam Bộ": "BinhPhuoc TayNinh BinhDuong DongNai BaRia-VungTau HoChiMinh",
    "Đồng bằng sông Cửu Long": "LongAn TienGiang BenTre TraVinh VinhLong DongThap AnGiang KienGiang CanTho HauGiang "
                               "SocTrang BacLieu CaMau",
}
TRONG_TAM = {"Tây Bắc": "LaiChau DienBien SonLa HoaBinh LaoCai YenBai", "Hà Nội": "HaNoi", "TP.HCM": "HoChiMinh"}


def co_dau_cach(ten):
    """'HồChíMinh' -> 'Hồ Chí Minh' (GADM bỏ dấu cách)."""
    ra = ""
    for i, c in enumerate(ten):
        if i and c.isupper() and ten[i - 1].islower():
            ra += " "
        ra += c
    return ra


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    vn = unary_union([shape(f["geometry"]) for f in json.loads((RG / "gadm41_VNM_0.json").read_text(encoding="utf-8"))["features"]])
    tinh = json.loads((RG / "gadm41_VNM_1.json").read_text(encoding="utf-8"))["features"]
    hinh = [shape(f["geometry"]) for f in tinh]
    cay = STRtree(hinh)
    vung_cua = {m: v for v, ds in VUNG.items() for m in ds.split()}
    tt_cua = {m: v for v, ds in TRONG_TAM.items() for m in ds.split()}
    tt_cua.update({m: "ĐBSCL" for m in VUNG["Đồng bằng sông Cửu Long"].split()})
    so_lon, so_lat = math.ceil((VN["lon_max"] - VN["lon_min"]) / BUOC - 1e-9), math.ceil((VN["lat_max"] - VN["lat_min"]) / BUOC - 1e-9)
    dong = []
    for i in range(so_lon):
        for j in range(so_lat):
            x0, y0 = VN["lon_min"] + i * BUOC, VN["lat_min"] + j * BUOC
            o = box(x0, y0, x0 + BUOC, y0 + BUOC)
            ty_le = vn.intersection(o).area / o.area
            ten = ma = ""
            if ty_le > 0:
                tot = max(cay.query(o), key=lambda k: hinh[k].intersection(o).area, default=None)
                if tot is not None and hinh[tot].intersection(o).area > 0:
                    ma = tinh[tot]["properties"]["VARNAME_1"]
                    ten = co_dau_cach(tinh[tot]["properties"]["NAME_1"])
            dong.append({"o_lat": j, "o_lon": i, "lat_tam": round(y0 + BUOC / 2, 3), "lon_tam": round(x0 + BUOC / 2, 3),
                         "ty_le_dat_vn": round(ty_le, 3), "tinh": ten, "vung": vung_cua.get(ma, ""),
                         "vung_trong_tam": tt_cua.get(ma, "")})
    ra = RG / "o_luoi_0.1.csv"
    with open(ra, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dong[0]))
        w.writeheader()
        w.writerows(dong)
    co_vn = [d for d in dong if d["ty_le_dat_vn"] > 0]
    print(f"{len(dong)} o trong khung, {len(co_vn)} o cham dat lien VN, {sum(d['ty_le_dat_vn'] >= 0.5 for d in dong)} o >= 50% dat VN")
    for v in list(TRONG_TAM) + ["ĐBSCL"]:
        print(f"  {v}: {sum(d['vung_trong_tam'] == v for d in dong)} o")
    thieu = {m for m in vung_cua} - {t['properties']['VARNAME_1'] for t in tinh}
    if thieu:
        print("!! ma tinh khong khop GADM:", thieu)
    print(f"=> {ra}")


if __name__ == "__main__":
    main()
