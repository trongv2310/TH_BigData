"""
GĐ10: dự báo cột CO từng ô cho D+1 … D+N từ dữ liệu thật (N là tầm đạt tiêu chí, huan_luyen.py chọn và ghi vào mô hình), D = hôm nay (giờ VN); CO gần nhất lấy trong D và 2 ngày trước.

Vào: CO NRTI theo lượt bay do consumer gom (data/app/stream/nrt/o_luot.jsonl), điểm cháy FIRMS 24 giờ (firms_24h.json),
     dự báo thời tiết Open-Meteo cho 137 điểm lưới 0,5° (cùng biến, cùng giờ 13:00 VN như lúc huấn luyện),
     mô hình data/ket_qua/gd10/mo_hinh.joblib (huan_luyen.py).
Ra (không ghi đè lần chạy cũ):
     data/app/stream/nrt/du_bao/<ngày mốc>_<giờ chạy>.json   dự báo từng ô, ngưỡng P95, trung bình vùng, nguồn
     data/app/stream/nrt/du_bao_lich_su.jsonl              mỗi lần chạy một dòng (tóm tắt + tên file)
     data/app/stream/nrt/du_bao_doi_chieu.json             dự báo cũ so với số đo thật khi ngày đích đã có lượt bay
                                                           (tính lại từ hai nguồn trên mỗi lần chạy)

    py -3.13 pipeline/du_bao/chay_nrt.py                   # Windows
    /mnt/c/.../Python313/python.exe pipeline/du_bao/chay_nrt.py --neu-co-luot-moi   # WSL, demo_stream.sh gọi sau mỗi lượt bay
"""
import argparse
import datetime as dt
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "pipeline" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dac_trung import LAT0, LON0, NI, NJ, THOI_TIET, TUOI_TOI_DA, VUNG, dac_trung_moc, gio_uv, mua_trong_nam, toa_do  # noqa: E402
from ghi_so_do import ghi  # noqa: E402

NRT = GOC / "data" / "app" / "stream" / "nrt"
RA = NRT / "du_bao"
LICH_SU = NRT / "du_bao_lich_su.jsonl"
DOI_CHIEU = NRT / "du_bao_doi_chieu.json"
MO_HINH = GOC / "data" / "ket_qua" / "gd10" / "mo_hinh.joblib"
DIEM_TT = GOC / "data" / "raw" / "open_meteo" / "thoi_tiet_0.5" / "diem_luoi.csv"
API_DU_BAO = "https://api.open-meteo.com/v1/forecast"
BIEN_TT = "temperature_2m,relative_humidity_2m,precipitation,surface_pressure,cloud_cover,wind_speed_10m,wind_direction_10m"


def doc_jsonl(p):
    if not p.exists():
        return []
    ra = []
    for d in p.read_text(encoding="utf-8").splitlines():
        try:
            ra.append(json.loads(d))
        except json.JSONDecodeError:   # dòng đang ghi dở
            pass
    return ra


def co_theo_ngay():
    """CO trung bình ô–ngày từ các lượt bay thật: {ngày: (mảng NI × NJ, danh sách quỹ đạo)}."""
    df = pd.DataFrame(doc_jsonl(NRT / "o_luot.jsonl"))
    if df.empty:
        sys.exit("!! Chua co du lieu that (o_luot.jsonl trong). Bat: bash pipeline/infra/demo_stream.sh bat_that")
    df = df[(df["o_lat"] >= 0) & (df["o_lat"] < NI) & (df["o_lon"] >= 0) & (df["o_lon"] < NJ)]
    g = df.groupby(["ngay_vn", "o_lat", "o_lon"], as_index=False)[["tong_co", "so_diem"]].sum()
    ra = {}
    for ngay, d in g.groupby("ngay_vn"):
        a = np.full((NI, NJ), np.nan, np.float32)
        a[d["o_lat"], d["o_lon"]] = (d["tong_co"] / d["so_diem"]).to_numpy(np.float32)
        ra[dt.date.fromisoformat(ngay)] = (a, sorted(int(q) for q in df.loc[df["ngay_vn"] == ngay, "qd"].unique()))
    return ra


def chay_24h():
    """Điểm cháy FIRMS 24 giờ theo ô. Lúc huấn luyện FIRMS là file theo quốc gia (chỉ điểm trong VN) còn file 24 giờ phủ cả khung
    (có Lào, Campuchia, nhiều gấp ~8 lần), nên chỉ giữ điểm rơi vào ô có đất liền VN (99,9% điểm lúc huấn luyện nằm trong các ô này)."""
    p = NRT / "firms_24h.json"
    F = np.zeros((NI, NJ), np.float32)
    if not p.exists():
        return F, {"co": False}
    lu = pd.read_parquet(GOC / "data" / "app" / "o_luoi.parquet", columns=["o_lat", "o_lon", "ty_le_dat_vn"])
    lu = lu[(lu["o_lat"] < NI) & (lu["o_lon"] < NJ)]
    vn = np.zeros((NI, NJ), bool)
    vn[lu["o_lat"], lu["o_lon"]] = lu["ty_le_dat_vn"].to_numpy() > 0
    d = json.loads(p.read_text(encoding="utf-8"))
    khung = 0
    for diem in d.get("diem", []):
        i, j = int(np.floor((diem[0] - LAT0) / 0.1)), int(np.floor((diem[1] - LON0) / 0.1))
        if 0 <= i < NI and 0 <= j < NJ:
            khung += 1
            if vn[i, j]:
                F[i, j] += 1
    return F, {"co": True, "tai_luc": d.get("tai_luc"), "so_diem": d.get("so_diem"), "so_diem_trong_khung": khung,
               "so_diem_vn": int(F.sum())}


def thoi_tiet_du_bao(ngay_dich):
    """Dự báo Open-Meteo cho 137 điểm 0,5°: lúc 06:00 UTC (13:00 VN) của mỗi ngày đích, mưa cộng theo ngày giờ VN.
    Trả về {ngày: {biến: mảng NI × NJ}} (ô 0,1° nhận giá trị của điểm 0,5° chứa nó) và thông tin nguồn."""
    diem = pd.read_csv(DIEM_TT)
    tu, den = ngay_dich[0] - dt.timedelta(days=1), ngay_dich[-1]
    ts = {"latitude": ",".join(map(str, diem["lat"])), "longitude": ",".join(map(str, diem["lon"])), "hourly": BIEN_TT,
          "start_date": tu.isoformat(), "end_date": den.isoformat(), "timezone": "GMT", "wind_speed_unit": "ms"}
    url = API_DU_BAO + "?" + urllib.parse.urlencode(ts)
    for lan in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                kq = json.loads(r.read().decode("utf-8"))
            break
        except OSError as e:
            if lan == 2:
                raise
            print(f"   Open-Meteo loi ({e}), thu lai", flush=True)
            time.sleep(5)
    kq = kq if isinstance(kq, list) else [kq]
    ra = {d: {b: np.full((NI, NJ), np.nan, np.float32) for b in THOI_TIET} for d in ngay_dich}
    for (_, p), k in zip(diem.iterrows(), kq):
        h = pd.DataFrame(k["hourly"])
        h["time"] = pd.to_datetime(h["time"])
        h["ngay_vn"] = (h["time"] + pd.Timedelta(hours=7)).dt.date
        i0, j0 = int(p["o_lat"]) * 5, int(p["o_lon"]) * 5
        for d in ngay_dich:
            dong = h[h["time"] == pd.Timestamp(d) + pd.Timedelta(hours=6)]
            if dong.empty:
                continue
            dong = dong.iloc[0]
            u, v = gio_uv(dong["wind_speed_10m"], dong["wind_direction_10m"])
            gt = {"nhiet_do": dong["temperature_2m"], "do_am": dong["relative_humidity_2m"], "ap_suat": dong["surface_pressure"],
                  "may": dong["cloud_cover"], "toc_do_gio": dong["wind_speed_10m"], "gio_u": u, "gio_v": v,
                  "mua_ngay": h.loc[h["ngay_vn"] == d, "precipitation"].sum(min_count=1)}
            for b, x in gt.items():
                ra[d][b][i0:i0 + 5, j0:j0 + 5] = np.float32(x) if x is not None else np.nan
    return ra, {"api": API_DU_BAO, "lay_luc": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                "so_diem": len(kq), "gio": "06:00 UTC (13:00 VN); mưa cộng theo ngày giờ VN"}


def trung_binh_vung(gia_tri, mat_na, vung):
    """Trung bình theo vùng của các ô có giá trị trong mat_na."""
    ra = {}
    for v in VUNG:
        m = mat_na & (True if v == "Cả nước" else (vung == v)) & np.isfinite(gia_tri)
        ra[v] = {"co_tb": float(np.mean(gia_tri[m])) if m.any() else None, "so_o": int(m.sum())}
    return ra


def doi_chieu(co_ngay, bo):
    """So mọi dự báo đã phát ra với số đo thật của ngày đích (chỉ ô có số đo). Tính lại toàn bộ mỗi lần."""
    dat, vung = bo["dat"], bo["vung"]
    ra = []
    for ls in doc_jsonl(LICH_SU):
        p = RA / ls["file"]
        if not p.exists():
            continue
        f = json.loads(p.read_text(encoding="utf-8"))
        oi, oj = np.array(f["o"]).T
        for tam in f["tam"]:
            d = dt.date.fromisoformat(tam["ngay_dich"])
            if d not in co_ngay:
                continue
            thuc = co_ngay[d][0][oi, oj]
            du = np.array(tam["du_bao"], np.float64)
            giu = np.array(f["co_gan"], np.float64)
            m = np.isfinite(thuc) & np.isfinite(du)
            if m.sum() < 20:
                continue
            e = du[m] - thuc[m]
            mg = m & np.isfinite(giu)
            dong = {"chay_luc": f["chay_luc"], "ngay_moc": f["ngay_moc"], "ngay_dich": tam["ngay_dich"], "h": tam["h"],
                    "phuong_phap": tam["phuong_phap"], "so_o": int(m.sum()), "quy_dao_thuc_te": co_ngay[d][1],
                    "rmse": float(np.sqrt(np.mean(e ** 2))), "mae": float(np.mean(np.abs(e))), "lech_tb": float(np.mean(e)),
                    "rmse_giu_co_gan_nhat": float(np.sqrt(np.mean((giu[mg] - thuc[mg]) ** 2))) if mg.any() else None,
                    "vung": {}}
            for v in VUNG:
                mv = m & (True if v == "Cả nước" else (vung[oi, oj] == v))
                if mv.sum() >= 5:
                    dong["vung"][v] = {"du_bao": float(du[mv].mean()), "thuc_te": float(thuc[mv].mean()), "so_o": int(mv.sum())}
            ra.append(dong)
    return ra


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--ngay-moc", help="YYYY-MM-DD; mặc định hôm nay (giờ VN)")
    ap.add_argument("--neu-co-luot-moi", action="store_true", help="chỉ chạy khi có lượt bay mới so với lần chạy trước")
    ap.add_argument("--khong-ghi-so-do", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    bo = joblib.load(MO_HINH)
    co_ngay = co_theo_ngay()
    hom_nay = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date()
    # mốc mặc định là hôm nay (giờ VN); trước lượt bay trong ngày thì CO gần nhất là của hôm qua (tuoi = 1).
    # Dữ liệu thật cũ quá 2 ngày thì lấy ngày có dữ liệu mới nhất làm mốc.
    moc = dt.date.fromisoformat(a.ngay_moc) if a.ngay_moc else         hom_nay if (hom_nay - max(co_ngay)).days <= TUOI_TOI_DA else max(co_ngay)
    ngay3 = [moc - dt.timedelta(days=k) for k in (2, 1, 0)]
    quy_dao = sorted({q for d in ngay3 if d in co_ngay for q in co_ngay[d][1]})
    lich_su = doc_jsonl(LICH_SU)
    so_o_moc = int(np.isfinite(co_ngay[moc][0]).sum()) if moc in co_ngay else 0
    if a.neu_co_luot_moi:
        cu = lich_su[-1] if lich_su else {}
        tuoi_tep = time.time() - (NRT / "o_luot.jsonl").stat().st_mtime
        if (cu.get("quy_dao") == quy_dao and cu.get("ngay_moc") == moc.isoformat() and cu.get("so_o_moc") == so_o_moc)                 or tuoi_tep < 90:   # chưa có gì mới, hoặc consumer còn đang ghi lượt bay
            print(f"{dt.datetime.now():%H:%M} chua co luot bay moi hoac consumer dang ghi (moc {moc}, quy dao {quy_dao}), bo qua.")
            DOI_CHIEU.write_text(json.dumps(doi_chieu(co_ngay, bo), ensure_ascii=False, indent=1), encoding="utf-8")
            return

    dat, vung, clim = bo["dat"], bo["vung"], bo.get("clim_chay_that", bo["clim"])
    C = np.stack([co_ngay[d][0] if d in co_ngay else np.full((NI, NJ), np.nan, np.float32) for d in ngay3])
    A = C - np.stack([clim[d.month - 1] for d in ngay3])
    F = np.zeros((3, NI, NJ), np.float32)
    F[2], nguon_chay = chay_24h()          # FIRMS 24 giờ ≈ điểm cháy của ngày mốc
    lop = {k: v[2] for k, v in dac_trung_moc(C, A, F, dat).items()}
    tam = bo["tam"]
    ngay_dich = [moc + dt.timedelta(days=h) for h in tam]
    tt, nguon_tt = thoi_tiet_du_bao(ngay_dich)
    lat, lon = toa_do()
    oi, oj = np.nonzero(dat)
    so_ngay_co = sum(d in co_ngay for d in ngay3)
    chay_luc = dt.datetime.now().astimezone()
    tom = {t["h"]: t for t in bo["danh_gia"]["tam"]}
    ket_qua = {"chay_luc": chay_luc.isoformat(timespec="seconds"), "ngay_moc": moc.isoformat(),
               "nguon": {"co": {"tep": "o_luot.jsonl (Sentinel-5P NRTI qua Kafka + Spark)", "quy_dao": quy_dao,
                                "ngay_co_so_do": [d.isoformat() for d in ngay3 if d in co_ngay],
                                "so_o_dat_co_so_do_ngay_moc": int((np.isfinite(C[2]) & dat).sum())},
                         "chay": nguon_chay, "thoi_tiet": nguon_tt, "mo_hinh": {"tao_luc": bo["tao_luc"], "tep": MO_HINH.name}},
               "o": [[int(i), int(j)] for i, j in zip(oi, oj)],
               "co_gan": [None if not np.isfinite(x) else round(float(x), 6) for x in lop["co_gan"][oi, oj]],
               "tuoi": [int(x) for x in lop["tuoi"][oi, oj]], "tam": []}
    for h, d in zip(tam, ngay_dich):
        sn, cn = mua_trong_nam(d)
        X = {k: lop[k][oi, oj] for k in lop}
        X.update(clim_dich=clim[d.month - 1][oi, oj], sin_ngay=np.full(len(oi), sn, np.float32),
                 cos_ngay=np.full(len(oi), cn, np.float32), lat=lat[oi, oj], lon=lon[oi, oj])
        X.update({b: tt[d][b][oi, oj] for b in THOI_TIET})
        X = pd.DataFrame(X)[bo["dac_trung"]]
        clim_d = X["clim_dich"].to_numpy()
        t = tom[h]
        # dùng mô hình nếu nó hơn mốc tốt nhất trên test 2025, không thì dùng mốc tốt nhất (ghi rõ trong file)
        phuong_phap = "hgb" if t["cai_thien_pct"] > 0 else t["moc_tot_nhat"]
        if phuong_phap == "hgb":
            du = clim_d + bo["mo_hinh"][h].predict(X)
        elif phuong_phap == "giu_co_gan_nhat":
            du = np.where(np.isfinite(X["co_gan"]), X["co_gan"], clim_d)
        elif phuong_phap == "tron_khi_hau_do_lech":
            du = clim_d + bo["he_so_tron"][h] * np.nan_to_num(X["lech_gan"].to_numpy())
        else:
            du = clim_d
        du = np.where(np.isfinite(clim_d), du, np.nan)      # ô chưa có khí hậu ô–tháng: không dự báo
        ng = bo["nguong"][d.month - 1][oi, oj]
        du, ng = np.round(du, 6), np.round(ng, 6)          # so trên đúng số đã ghi ra file, để app đếm ô vượt khớp
        vuot = np.isfinite(du) & np.isfinite(ng) & (du > ng)
        luoi = np.full((NI, NJ), np.nan)
        luoi[oi, oj] = du
        ket_qua["tam"].append({
            "h": h, "ngay_dich": d.isoformat(), "phuong_phap": phuong_phap,
            "du_bao": [None if not np.isfinite(x) else round(float(x), 6) for x in du],
            "nguong": [None if not np.isfinite(x) else round(float(x), 6) for x in ng],
            "so_o_du_bao": int(np.isfinite(du).sum()), "so_o_vuot_p95": int(vuot.sum()),
            "thieu_thoi_tiet": int(X[THOI_TIET].isna().any(axis=1).sum()),
            "vung": trung_binh_vung(luoi, dat, vung),
            "danh_gia_test_2025": {"rmse": t["phuong_an"][phuong_phap]["rmse"], "r2": t["phuong_an"][phuong_phap]["r2"],
                                   "moc_tot_nhat": t["moc_tot_nhat"], "rmse_moc_tot_nhat": t["phuong_an"][t["moc_tot_nhat"]]["rmse"],
                                   "cai_thien_pct": t["cai_thien_pct"]}})
    RA.mkdir(parents=True, exist_ok=True)
    ten = f"{moc.isoformat()}_{chay_luc:%Y%m%dT%H%M%S}.json"
    (RA / ten).write_text(json.dumps(ket_qua, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    dong = {"chay_luc": ket_qua["chay_luc"], "ngay_moc": ket_qua["ngay_moc"], "file": ten, "quy_dao": quy_dao,
            "so_ngay_co_so_do": so_ngay_co, "so_o_moc": so_o_moc, "so_diem_chay_24h_vn": nguon_chay.get("so_diem_vn"),
            "tam": [{k: t[k] for k in ("h", "ngay_dich", "phuong_phap", "so_o_du_bao", "so_o_vuot_p95")} |
                    {"ca_nuoc": t["vung"]["Cả nước"]["co_tb"]} for t in ket_qua["tam"]],
            "giay": round(time.time() - t0, 1)}
    with LICH_SU.open("a", encoding="utf-8") as f:
        f.write(json.dumps(dong, ensure_ascii=False) + "\n")
    doi = doi_chieu(co_ngay, bo)
    DOI_CHIEU.write_text(json.dumps(doi, ensure_ascii=False, indent=1), encoding="utf-8")
    if not a.khong_ghi_so_do:
        ghi("10", "du_bao_nrt", "thoi_gian_chay", dong["giay"], "s", nhan=moc.isoformat(),
            ghi_chu=f"quy dao {quy_dao}; gom tai du bao thoi tiet Open-Meteo")
        for t in ket_qua["tam"]:
            ghi("10", "du_bao_nrt", "so_o_vuot_p95", t["so_o_vuot_p95"], "o", phuong_an=t["phuong_phap"],
                nhan=f"moc {moc}|h={t['h']}", ghi_chu=f"tren {t['so_o_du_bao']} o >= 50% dat VN")
            ghi("10", "du_bao_nrt", "co_tb_ca_nuoc_du_bao", round(t["vung"]["Cả nước"]["co_tb"], 6), "mol/m2",
                phuong_an=t["phuong_phap"], nhan=f"moc {moc}|h={t['h']}")
    print(f"Du bao moc {moc} (quy dao {quy_dao}, {so_ngay_co}/3 ngay co so do) -> {RA / ten}  [{dong['giay']} s]")
    for t in ket_qua["tam"]:
        v = t["vung"]
        print(f"  {t['ngay_dich']} (h={t['h']}, {t['phuong_phap']}): " +
              ", ".join(f"{k} {v[k]['co_tb']:.4f}" for k in VUNG if v[k]["co_tb"] is not None) +
              f" | {t['so_o_vuot_p95']}/{t['so_o_du_bao']} o vuot P95")
    print(f"Doi chieu du bao cu voi so do that: {len(doi)} dong -> {DOI_CHIEU}")


if __name__ == "__main__":
    main()
