"""
GĐ10: huấn luyện mô hình dự báo cột CO ô–ngày cho D+1, D+2, D+3 và so với ba mốc.

Đọc bản xuất kết quả batch (cùng nội dung với HDFS): data/app/o_ngay (= /co_vetinh/o_ngay), data/app/diem_chay.parquet (= firms),
data/app/o_luoi.parquet, data/app/nguong_p95.parquet. Train: ngày đích thuộc 2024; test: ngày đích thuộc 2025. Khí hậu ô–tháng lấy từ 2024.
Mô hình: scikit-learn HistGradientBoostingRegressor, mỗi tầm một mô hình, học độ lệch so với khí hậu ô–tháng của ngày đích (QD-012).

    py -3.13 pipeline/du_bao/huan_luyen.py            # cần Python có scikit-learn (Python 3.13 trên máy demo)
    py -3.13 pipeline/du_bao/huan_luyen.py --khong-ghi-so-do

Ra: data/ket_qua/gd10/mo_hinh.joblib (cho chay_nrt.py), data/ket_qua/gd10/danh_gia.csv, data/app/du_bao_danh_gia.json, số đo giai đoạn 10.
"""
import argparse
import datetime as dt
import json
import sys
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pyarrow.dataset as ds
from sklearn.ensemble import HistGradientBoostingRegressor

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "pipeline" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dac_trung import (DAC_TRUNG, DAC_TRUNG_MOC, LAT0, LON0, NI, NJ, THOI_TIET, VUNG,  # noqa: E402
                       dac_trung_moc, gio_uv, mua_trong_nam, toa_do)
from ghi_so_do import ghi  # noqa: E402

APP = GOC / "data" / "app"
RA = GOC / "data" / "ket_qua" / "gd10"
D0, D1 = dt.date(2024, 1, 1), dt.date(2025, 12, 31)
TAM = (1, 2, 3)
BO_NGAY = 7
TEN_PA = {"giu_co_gan_nhat": "Giữ CO đo gần nhất", "khi_hau_o_thang": "Khí hậu ô–tháng",
          "tron_khi_hau_do_lech": "Khí hậu + k × độ lệch hôm nay", "hgb": "Mô hình (HistGradientBoosting)",
          "hgb_khong_thoi_tiet": "Mô hình, bỏ thời tiết D+h"}
MOC = ["giu_co_gan_nhat", "khi_hau_o_thang", "tron_khi_hau_do_lech"]


def nap_luoi():
    """Dựng các khối dày (ngày × ô) từ bản xuất batch."""
    T = (D1 - D0).days + 1
    cot = ["o_lat", "o_lon", "ngay", "co_tb", "nhiet_do", "do_am", "ap_suat", "may", "toc_do_gio", "huong_gio", "mua_ngay"]
    on = ds.dataset(APP / "o_ngay", format="parquet", partitioning="hive").to_table(columns=cot).to_pandas()
    t = (pd.to_datetime(on["ngay"]) - pd.Timestamp(D0)).dt.days.to_numpy()
    i, j = on["o_lat"].to_numpy(), on["o_lon"].to_numpy()
    ok = (t >= 0) & (t < T) & (i >= 0) & (i < NI) & (j >= 0) & (j < NJ)
    t, i, j, on = t[ok], i[ok], j[ok], on[ok]
    C = np.full((T, NI, NJ), np.nan, np.float32)
    C[t, i, j] = on["co_tb"].to_numpy(np.float32)
    u, v = gio_uv(on["toc_do_gio"].to_numpy(np.float64), on["huong_gio"].to_numpy(np.float64))
    nguon = {"nhiet_do": on["nhiet_do"], "do_am": on["do_am"], "ap_suat": on["ap_suat"], "may": on["may"],
             "toc_do_gio": on["toc_do_gio"], "gio_u": u, "gio_v": v, "mua_ngay": on["mua_ngay"]}
    W = {}
    for ten in THOI_TIET:
        W[ten] = np.full((T, NI, NJ), np.nan, np.float32)
        W[ten][t, i, j] = np.asarray(nguon[ten], np.float32)

    fc = pd.read_parquet(APP / "diem_chay.parquet", columns=["lat", "lon", "ngay_vn"])
    ft = (pd.to_datetime(fc["ngay_vn"]) - pd.Timestamp(D0)).dt.days.to_numpy()
    fi = np.floor((fc["lat"].to_numpy() - LAT0) / 0.1).astype(int)
    fj = np.floor((fc["lon"].to_numpy() - LON0) / 0.1).astype(int)
    ok = (ft >= 0) & (ft < T) & (fi >= 0) & (fi < NI) & (fj >= 0) & (fj < NJ)
    F = np.zeros((T, NI, NJ), np.float32)
    np.add.at(F, (ft[ok], fi[ok], fj[ok]), 1)

    lu = pd.read_parquet(APP / "o_luoi.parquet")
    lu = lu[(lu["o_lat"] < NI) & (lu["o_lon"] < NJ)]
    dat = np.zeros((NI, NJ), bool)
    vung = np.full((NI, NJ), "", object)
    dat[lu["o_lat"], lu["o_lon"]] = lu["ty_le_dat_vn"].to_numpy() >= 0.5
    vung[lu["o_lat"], lu["o_lon"]] = lu["vung_trong_tam"].fillna("").to_numpy()

    ng = pd.read_parquet(APP / "nguong_p95.parquet", columns=["o_lat", "o_lon", "thang_trong_nam", "nguong"])
    ng = ng[(ng["o_lat"] < NI) & (ng["o_lon"] < NJ)]
    N = np.full((12, NI, NJ), np.nan, np.float32)
    N[ng["thang_trong_nam"] - 1, ng["o_lat"], ng["o_lon"]] = ng["nguong"].to_numpy(np.float32)
    print(f"o_ngay {len(on):,} dong, diem chay {int(ok.sum()):,}, o >= 50% dat VN {int(dat.sum()):,}", flush=True)
    return C, W, F, dat, vung, N


def khi_hau(C, ngay):
    """Khí hậu ô–tháng từ năm 2024 (12 × NI × NJ)."""
    thang = np.array([d.month for d in ngay])
    nam = np.array([d.year for d in ngay])
    clim = np.full((12, NI, NJ), np.nan, np.float32)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)   # ô không có số đo nào trong tháng → NaN
        for m in range(1, 13):
            clim[m - 1] = np.nanmean(C[(thang == m) & (nam == 2024)], axis=0)
    return clim, thang


def khi_hau_theo_ngay(C, ngay, clim, thang, cach):
    """Khí hậu dùng cho từng ngày (T × NI × NJ). Ngày 2025: khí hậu ô–tháng 2024 (ngoài mẫu).
    Ngày 2024 (train): 'trong_mau' dùng luôn trung bình tháng có chứa chính ngày đó; 'bo_cua_so' bỏ các ngày trong ±BO_NGAY
    quanh ngày đó, để khí hậu lúc train cũng "chưa thấy" số đo đích như lúc test (QD-012)."""
    K = clim[thang - 1].copy()
    if cach == "trong_mau":
        return K
    nam = np.array([d.year for d in ngay])
    for m in range(1, 13):
        idx = np.nonzero((thang == m) & (nam == 2024))[0]
        x = C[idx]
        co = np.isfinite(x)
        s = np.concatenate([np.zeros((1, NI, NJ)), np.cumsum(np.where(co, x, 0), axis=0, dtype=np.float64)])
        n = np.concatenate([np.zeros((1, NI, NJ)), np.cumsum(co, axis=0, dtype=np.float64)])
        for k in range(len(idx)):
            a, b = max(0, k - BO_NGAY), min(len(idx), k + BO_NGAY + 1)
            con_n = n[-1] - (n[b] - n[a])
            with np.errstate(invalid="ignore", divide="ignore"):
                K[idx[k]] = np.where(con_n >= 3, (s[-1] - (s[b] - s[a])) / con_n, np.nan)
    return K


def bang_tam(h, C, W, moc, dat, vung, K, thang, N, ngay):
    """Bảng học cho tầm h: mỗi dòng một (ô, ngày đích D+h) có số đo; đặc trưng lấy ở ngày D."""
    T = C.shape[0]
    clim_dich = K[h:]                                    # (T-h, NI, NJ) khí hậu của ngày đích
    y = C[h:]
    co = np.isfinite(y) & np.isfinite(clim_dich) & dat[None]
    t, i, j = np.nonzero(co)                             # t = chỉ số ngày mốc D
    lat, lon = toa_do()
    sc = np.array([mua_trong_nam(ngay[k + h]) for k in range(T - h)], np.float32)
    cot = {ten: moc[ten][t, i, j] for ten in DAC_TRUNG_MOC}
    cot.update(clim_dich=clim_dich[t, i, j], sin_ngay=sc[t, 0], cos_ngay=sc[t, 1], lat=lat[i, j], lon=lon[i, j])
    cot.update({ten: W[ten][t + h, i, j] for ten in THOI_TIET})
    df = pd.DataFrame(cot)
    df["y"] = y[t, i, j]
    df["nguong"] = N[thang[t + h] - 1, i, j]
    df["t_dich"] = t + h
    df["vung"] = vung[i, j]
    df["nam"] = np.array([d.year for d in ngay])[t + h]
    return df


def danh_gia(y, p):
    e = p - y
    return {"rmse": float(np.sqrt(np.mean(e ** 2))), "mae": float(np.mean(np.abs(e))),
            "r2": float(1 - np.sum(e ** 2) / np.sum((y - y.mean()) ** 2))}


def rmse_vung(df, cot):
    """RMSE của trung bình vùng theo ngày (Cả nước = mọi ô ≥ 50% đất VN)."""
    ra = {}
    for v in VUNG:
        d = df if v == "Cả nước" else df[df["vung"] == v]
        g = d.groupby("t_dich")[["y", cot]].mean()
        ra[v] = float(np.sqrt(np.mean((g[cot] - g["y"]) ** 2)))
    return ra


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--khong-ghi-so-do", action="store_true")
    ap.add_argument("--khi-hau-train", choices=["bo_cua_so", "trong_mau"], default="bo_cua_so",
                    help="cach tinh khi hau o-thang cho ngay train 2024 (test luon dung khi hau 2024)")
    ap.add_argument("--khong-luu", action="store_true", help="chi do, khong ghi mo hinh va bang cho app")
    a = ap.parse_args()
    so_do = (lambda *x, **k: None) if a.khong_ghi_so_do else ghi
    tn = "du_bao" if a.khi_hau_train == "bo_cua_so" else "du_bao_khi_hau_trong_mau"   # tên thí nghiệm trong metrics
    t0 = time.time()
    ngay = [D0 + dt.timedelta(days=k) for k in range((D1 - D0).days + 1)]
    C, W, F, dat, vung, N = nap_luoi()
    clim, thang = khi_hau(C, ngay)
    K = khi_hau_theo_ngay(C, ngay, clim, thang, a.khi_hau_train)
    A = C - K
    moc = dac_trung_moc(C, A, F, dat)
    print(f"dung luoi + dac trung moc: {time.time() - t0:.1f}s", flush=True)
    so_do("10", tn, "thoi_gian_dung_dac_trung", round(time.time() - t0, 1), "s", ghi_chu="Python 3.13 numpy, tren ban xuat o_ngay")

    mo_hinh, he_so, dong_bang, dong_vung = {}, {}, [], []
    tom_tat = {"tam": []}
    for h in TAM:
        df = bang_tam(h, C, W, moc, dat, vung, K, thang, N, ngay)
        tr, te = df[df["nam"] == 2024], df[df["nam"] == 2025].copy()
        y_lech_tr = tr["y"] - tr["clim_dich"]
        # mốc trộn: khí hậu ngày đích + k × độ lệch gần nhất; k bình phương tối thiểu trên 2024
        m = tr["lech_gan"].notna()
        k = float((tr.loc[m, "lech_gan"] * y_lech_tr[m]).sum() / (tr.loc[m, "lech_gan"] ** 2).sum())
        he_so[h] = k
        te["giu_co_gan_nhat"] = te["co_gan"].fillna(te["clim_dich"])
        te["khi_hau_o_thang"] = te["clim_dich"]
        te["tron_khi_hau_do_lech"] = te["clim_dich"] + k * te["lech_gan"].fillna(0)
        giay = {}
        for ten, cot in (("hgb", DAC_TRUNG), ("hgb_khong_thoi_tiet", [c for c in DAC_TRUNG if c not in THOI_TIET])):
            t1 = time.time()
            mh = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, max_leaf_nodes=63, min_samples_leaf=100,
                                               l2_regularization=1.0, early_stopping=True, validation_fraction=0.1,
                                               n_iter_no_change=20, random_state=7)
            mh.fit(tr[cot], y_lech_tr)
            giay[ten] = time.time() - t1
            te[ten] = te["clim_dich"] + mh.predict(te[cot])
            if ten == "hgb":
                mo_hinh[h] = mh
            print(f"  h={h} {ten}: {mh.n_iter_} vong, {giay[ten]:.1f}s", flush=True)
        kq = {pa: danh_gia(te["y"].to_numpy(), te[pa].to_numpy()) for pa in TEN_PA}
        tot = min(MOC, key=lambda pa: kq[pa]["rmse"])
        cai_thien = 100 * (1 - kq["hgb"]["rmse"] / kq[tot]["rmse"])
        co_so_do = te["co_gan"].notna().mean()
        ghi_chu = f"train {len(tr)} o-ngay (dich 2024), test {len(te)} o-ngay (dich 2025); o >= 50% dat VN"
        for pa, v in kq.items():
            for cs, gt in v.items():
                so_do("10", tn, cs, round(gt, 6 if cs != "r2" else 4), "mol/m2" if cs != "r2" else "",
                      phuong_an=pa, nhan=f"h={h}", ghi_chu=ghi_chu)
        so_do("10", tn, "cai_thien_so_moc_tot_nhat", round(cai_thien, 2), "%", phuong_an="hgb", nhan=f"h={h}",
              ghi_chu=f"moc tot nhat: {tot}; RMSE")
        so_do("10", tn, "he_so_tron", round(k, 4), "", phuong_an="tron_khi_hau_do_lech", nhan=f"h={h}",
              ghi_chu="k binh phuong toi thieu tren 2024")
        so_do("10", tn, "so_dong_train", len(tr), "o-ngay", nhan=f"h={h}")
        so_do("10", tn, "so_dong_test", len(te), "o-ngay", nhan=f"h={h}")
        so_do("10", tn, "ti_le_co_co_gan", round(100 * co_so_do, 1), "%", nhan=f"h={h}",
              ghi_chu="dong test co so do CO cua o trong 3 ngay truoc moc")
        for ten, g in giay.items():
            so_do("10", tn, "thoi_gian_huan_luyen", round(g, 1), "s", phuong_an=ten, nhan=f"h={h}")
        # bắt ô vượt ngưỡng P95: trong số ô–ngày thật sự vượt, bao nhiêu % được dự báo vượt; dự báo vượt đúng bao nhiêu %
        vuot = te["y"] > te["nguong"]
        bat = {}
        for pa in ("giu_co_gan_nhat", "tron_khi_hau_do_lech", "hgb"):
            du = te[pa] > te["nguong"]
            bat[pa] = {"bat_duoc": float(100 * (du & vuot).sum() / max(vuot.sum(), 1)),
                       "dung": float(100 * (du & vuot).sum() / max(du.sum(), 1)), "so_du_bao_vuot": int(du.sum())}
            so_do("10", tn, "vuot_p95_bat_duoc", round(bat[pa]["bat_duoc"], 1), "%", phuong_an=pa, nhan=f"h={h}",
                  ghi_chu=f"{int(vuot.sum())} o-ngay test that su vuot P95")
            so_do("10", tn, "vuot_p95_dung", round(bat[pa]["dung"], 1), "%", phuong_an=pa, nhan=f"h={h}",
                  ghi_chu=f"{bat[pa]['so_du_bao_vuot']} o-ngay du bao vuot")
        rv = {pa: rmse_vung(te, pa) for pa in TEN_PA}
        for pa in TEN_PA:
            for v, gt in rv[pa].items():
                so_do("10", tn, "rmse_trung_binh_vung", round(gt, 6), "mol/m2", phuong_an=pa, nhan=f"h={h}|{v}")
                dong_vung.append({"tam": h, "phuong_an": pa, "vung": v, "rmse": gt})
        for pa, v in kq.items():
            dong_bang.append({"tam": h, "phuong_an": pa, "ten": TEN_PA[pa], **v, "so_dong_test": len(te)})
        tom_tat["tam"].append({"h": h, "moc_tot_nhat": tot, "cai_thien_pct": cai_thien, "he_so_tron": k,
                               "so_dong_train": len(tr), "so_dong_test": len(te), "ti_le_co_co_gan_pct": 100 * co_so_do,
                               "so_o_that_vuot_p95": int(vuot.sum()), "vuot_p95": bat,
                               "phuong_an": {pa: {**kq[pa], "rmse_vung": rv[pa]} for pa in TEN_PA}})
        print(f"h={h}: train {len(tr):,} test {len(te):,} k={k:.3f} | " +
              " | ".join(f"{pa} {kq[pa]['rmse']:.5f}/{kq[pa]['r2']:.3f}" for pa in TEN_PA) +
              f" | hon moc tot nhat ({tot}) {cai_thien:.1f}%", flush=True)

    if a.khong_luu:
        return
    RA.mkdir(parents=True, exist_ok=True)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        clim_2nam = np.stack([np.nanmean(C[thang == m], axis=0) for m in range(1, 13)]).astype(np.float32)
    # lúc chạy thật (2026) dùng khí hậu ô–tháng 2024–2025: cùng giai đoạn với ngưỡng P95, mỗi ô–tháng gấp đôi số quan sát
    joblib.dump({"mo_hinh": mo_hinh, "he_so_tron": he_so, "clim": clim, "clim_chay_that": clim_2nam, "dat": dat, "vung": vung, "nguong": N,
                 "dac_trung": DAC_TRUNG, "tao_luc": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                 "danh_gia": tom_tat}, RA / "mo_hinh.joblib", compress=3)
    pd.DataFrame(dong_bang).to_csv(RA / "danh_gia.csv", index=False, encoding="utf-8")
    pd.DataFrame(dong_vung).to_csv(RA / "danh_gia_vung.csv", index=False, encoding="utf-8")
    tom_tat.update(ten_phuong_an=TEN_PA, moc=MOC, train="ngày đích 2024", test="ngày đích 2025 (cả năm)",
                   khi_hau="trung bình ô–tháng 2024", thoi_tiet_huan_luyen="số đo ERA5 (Open-Meteo archive) của ngày đích",
                   thoi_tiet_chay_that="dự báo Open-Meteo", tao_luc=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                   )
    (APP / "du_bao_danh_gia.json").write_text(json.dumps(tom_tat, ensure_ascii=False, indent=1), encoding="utf-8")
    so_do("10", tn, "thoi_gian", round(time.time() - t0, 1), "s")
    print(f"xong {time.time() - t0:.0f}s -> {RA / 'mo_hinh.joblib'}, {APP / 'du_bao_danh_gia.json'}", flush=True)


if __name__ == "__main__":
    main()
