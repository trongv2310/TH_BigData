"""
GĐ09 đối chứng: cùng một quỹ đạo, so cột CO bản NRTI (dùng cho luồng dữ liệu thật) với bản OFFL (dùng cho batch và ngưỡng P95).
Nếu NRTI lệch có hệ thống so với OFFL thì so NRTI với ngưỡng P95 tính từ OFFL sẽ phát cảnh báo quá nhiều hoặc quá ít.
Chạy trong WSL (cần h5py, pandas, pyarrow, requests):

    python3 pipeline/tools/so_nrti_offl.py --quy-dao 47483 [--ghi-so-do]

File về data/raw/s5p_nrt/doi_chung/ (tải nguyên file cả hai bản: Harmony không cắt được NRTI và OFFL v3 của 2026).
So theo ô 0,1° có CO qa > 0,5 ở cả hai bản; đếm ô >= 50% đất liền VN vượt P95 ô–tháng của từng bản.
"""
import argparse
import datetime as dt
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import requests

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "pipeline" / "stream"))
sys.path.insert(0, str(GOC / "pipeline" / "thu_thap"))
sys.path.insert(0, str(GOC / "pipeline" / "tools"))
from producer_nrt import NRT, TEN, doc_mot_file, phien_nasa  # noqa: E402
from chung import CMR, UA, VN, tai_file  # noqa: E402
from ghi_so_do import ghi  # noqa: E402

OFFL = "S5P_L2__CO_____HiR"
DICH = GOC / "data" / "raw" / "s5p_nrt" / "doi_chung"


def granule(short_name, quy_dao, ngay):
    r = requests.get(CMR, params={"short_name": short_name, "bounding_box": f"{VN['lon_min']},{VN['lat_min']},{VN['lon_max']},{VN['lat_max']}",
                                  "temporal": f"{ngay}T00:00:00Z,{ngay}T23:59:59Z", "page_size": 50}, headers={"User-Agent": UA}, timeout=60)
    r.raise_for_status()
    return [e for e in r.json()["feed"]["entry"] if f"_{quy_dao}_" in e["title"]]


def o_luoi(df):
    d = df[df["qa"] > 0.5].copy()
    d["o_lat"] = np.floor((d["lat"] - 8.2) / 0.1).astype(int)
    d["o_lon"] = np.floor((d["lon"] - 102.1) / 0.1).astype(int)
    return d.groupby(["o_lat", "o_lon"])["co"].mean()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--quy-dao", nargs="+", type=int, default=[47483])
    ap.add_argument("--ghi-so-do", action="store_true")
    a = ap.parse_args()
    s = phien_nasa()
    nguong = pq.read_table(GOC / "data" / "app" / "nguong_p95.parquet").to_pandas()
    dat = pq.read_table(GOC / "data" / "app" / "o_luoi.parquet").to_pandas()[["o_lat", "o_lon", "ty_le_dat_vn"]]
    for qd in a.quy_dao:
        nrti = []
        # quỹ đạo NRTI có tên ngày trong tên file; tìm ngày bằng cách hỏi 10 ngày gần nhất
        for lui in range(0, 10):
            ngay = (dt.date.today() - dt.timedelta(days=lui)).isoformat()
            nrti = granule(NRT, qd, ngay)
            if nrti:
                break
        offl = granule(OFFL, qd, ngay) if nrti else []
        if not nrti or not offl:
            print(f"qd {qd}: thieu NRTI ({len(nrti)}) hoac OFFL ({len(offl)}), bo qua")
            continue
        bang = []
        for e in nrti:
            ten = e["title"].split(":")[-1]
            link = next(l["href"] for l in e["links"] if l["href"].endswith(".nc") and "/data/" in l["href"])
            tai_file(s, link, DICH / "nrti" / ten)
            bang.append(doc_mot_file(ten, (DICH / "nrti" / ten).read_bytes()))
        df_n = pd.concat(bang, ignore_index=True)
        thu_muc_o = DICH / "offl"
        co_san = list(thu_muc_o.glob(f"*_{qd}_*.nc"))
        if not co_san:
            # OFFL từ 2026 nằm ở collection v3 (C4392195724), Harmony chưa cắt được (capabilities subsetting = false)
            # như collection v2 dùng ở GĐ02, nên tải nguyên file (~220 MB) rồi cắt khi đọc.
            ten = offl[0]["title"].split(":")[-1]
            link = next(l["href"] for l in offl[0]["links"] if l["href"].endswith(".nc") and "/data/" in l["href"])
            tai_file(s, link, thu_muc_o / ten)
            co_san = list(thu_muc_o.glob(f"*_{qd}_*.nc"))
        df_o = doc_mot_file(co_san[0].name, co_san[0].read_bytes())
        n, o = o_luoi(df_n), o_luoi(df_o)
        chung = pd.concat({"nrti": n, "offl": o}, axis=1).dropna().reset_index()
        thang = int(ngay[5:7])
        chung = chung.merge(nguong[nguong["thang_trong_nam"] == thang][["o_lat", "o_lon", "nguong"]], how="left").merge(dat, how="left")
        dat_vn = chung[chung["ty_le_dat_vn"].fillna(0) >= 0.5]
        lech = chung["nrti"] - chung["offl"]
        kq = {"so_o_chung": len(chung), "co_nrti_tb": chung["nrti"].mean(), "co_offl_tb": chung["offl"].mean(),
              "lech_tb": lech.mean(), "lech_tb_pct": 100 * (chung["nrti"] / chung["offl"] - 1).median(),
              "tuong_quan": chung["nrti"].corr(chung["offl"]), "so_o_dat_vn": len(dat_vn),
              "vuot_p95_nrti": int((dat_vn["nrti"] > dat_vn["nguong"]).sum()), "vuot_p95_offl": int((dat_vn["offl"] > dat_vn["nguong"]).sum())}
        print(f"qd {qd} ({ngay}): {kq['so_o_chung']} o chung; CO TB NRTI {kq['co_nrti_tb']:.5f}, OFFL {kq['co_offl_tb']:.5f}, "
              f"lech TB {kq['lech_tb']:+.5f} mol/m2 (trung vi {kq['lech_tb_pct']:+.2f}%), r = {kq['tuong_quan']:.3f}; "
              f"o dat lien VN {kq['so_o_dat_vn']}: vuot P95 NRTI {kq['vuot_p95_nrti']}, OFFL {kq['vuot_p95_offl']}")
        if a.ghi_so_do:
            nhan = f"{ngay} qd {qd}"
            for chi_so, gt, dv, pa in (("so_o_chung", kq["so_o_chung"], "o", ""), ("co_tb", round(kq["co_nrti_tb"], 6), "mol/m2", "nrti"),
                                       ("co_tb", round(kq["co_offl_tb"], 6), "mol/m2", "offl"),
                                       ("lech_trung_vi", round(kq["lech_tb_pct"], 2), "%", "nrti_tru_offl"),
                                       ("tuong_quan", round(kq["tuong_quan"], 3), "r", ""),
                                       ("so_o_dat_vn", kq["so_o_dat_vn"], "o", ""),
                                       ("vuot_p95", kq["vuot_p95_nrti"], "o", "nrti"), ("vuot_p95", kq["vuot_p95_offl"], "o", "offl")):
                ghi("09", "nrti_vs_offl", chi_so, float(gt) if isinstance(gt, float) or hasattr(gt, "dtype") else gt, dv, phuong_an=pa, nhan=nhan, ghi_chu="o 0,1 do co CO qa > 0,5 o ca hai ban")


if __name__ == "__main__":
    main()
