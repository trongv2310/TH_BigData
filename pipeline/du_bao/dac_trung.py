"""
Đặc trưng chung cho dự báo cột CO 1–3 ngày (GĐ10), dùng cả lúc huấn luyện (huan_luyen.py) lẫn lúc chạy thật (chay_nrt.py).

Mọi thứ dựng trên lưới dày (ngày × 152 × 74 ô 0,1°, gốc 8,2°N, 102,1°E như o_ngay):
  A[t]  độ lệch CO của ô so với khí hậu ô–tháng (mol/m²), NaN khi ô không có số đo
  F[t]  số điểm cháy FIRMS trong ô
Đặc trưng của ngày mốc D chỉ lấy từ D và 2 ngày trước (thứ đã biết vào ngày D); khí hậu, mùa, thời tiết lấy cho ngày đích D+h.
"""
import math
import warnings

import numpy as np

LAT0, LON0, BUOC, NI, NJ = 8.2, 102.1, 0.1, 152, 74
TUOI_TOI_DA = 2          # CO "gần nhất" = ngày D hoặc tối đa 2 ngày trước
BAN_KINH_VUNG = 5        # 11 × 11 ô ≈ 1,1°
THOI_TIET = ["nhiet_do", "do_am", "ap_suat", "may", "toc_do_gio", "gio_u", "gio_v", "mua_ngay"]
DAC_TRUNG_MOC = ["co_gan", "tuoi", "lech_gan", "lech_3x3", "lech_vung", "lech_ca_nuoc",
                 "chay_o", "chay_3x3", "chay_vung", "chay_khung"]
DAC_TRUNG = DAC_TRUNG_MOC + ["clim_dich", "sin_ngay", "cos_ngay", "lat", "lon"] + THOI_TIET
VUNG = ["Cả nước", "Tây Bắc", "Hà Nội", "TP.HCM", "ĐBSCL"]


def tong_cua_so(a, r):
    """Tổng trong cửa sổ (2r+1)² ô quanh mỗi ô, trên hai trục cuối; a không có NaN."""
    k = 2 * r + 1
    p = np.pad(a.astype(np.float64), [(0, 0)] * (a.ndim - 2) + [(r + 1, r), (r + 1, r)])
    c = p.cumsum(-2).cumsum(-1)
    return c[..., k:, k:] - c[..., :-k, k:] - c[..., k:, :-k] + c[..., :-k, :-k]


def tb_cua_so(a, r):
    """Trung bình các ô có số liệu trong cửa sổ (2r+1)², NaN khi cả cửa sổ trống."""
    co = np.isfinite(a)
    s, n = tong_cua_so(np.where(co, a, 0.0), r), tong_cua_so(co.astype(np.float64), r)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n > 0, s / n, np.nan).astype(np.float32)


def gan_nhat(x):
    """Giá trị gần nhất trong [t-2, t] theo trục 0 và số ngày đã cũ (3 = không có)."""
    v, tuoi = x.copy(), np.where(np.isfinite(x), 0, 3).astype(np.int8)
    for k in range(1, TUOI_TOI_DA + 1):
        truoc = np.full_like(x, np.nan)
        truoc[k:] = x[:-k]
        dien = ~np.isfinite(v) & np.isfinite(truoc)
        v[dien], tuoi[dien] = truoc[dien], k
    return v, tuoi


def dac_trung_moc(C, A, F, dat):
    """Các lớp đặc trưng của ngày mốc cho mọi t: dict tên → mảng (T, NI, NJ) float32.
    C: CO (mol/m²), A: độ lệch so với khí hậu, F: số điểm cháy; dat: mặt nạ ô ≥ 50% đất liền VN."""
    co_gan, tuoi = gan_nhat(C)
    lech_gan, _ = gan_nhat(A)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)   # ngày không có số đo nào → NaN
        ca_nuoc = np.nanmean(np.where(dat, lech_gan, np.nan), axis=(1, 2))
    T = C.shape[0]
    return {
        "co_gan": co_gan.astype(np.float32), "tuoi": tuoi.astype(np.float32), "lech_gan": lech_gan.astype(np.float32),
        "lech_3x3": tb_cua_so(lech_gan, 1), "lech_vung": tb_cua_so(lech_gan, BAN_KINH_VUNG),
        "lech_ca_nuoc": np.broadcast_to(ca_nuoc[:, None, None], (T, NI, NJ)).astype(np.float32),
        "chay_o": np.log1p(F).astype(np.float32), "chay_3x3": np.log1p(tong_cua_so(F, 1)).astype(np.float32),
        "chay_vung": np.log1p(tong_cua_so(F, BAN_KINH_VUNG)).astype(np.float32),
        "chay_khung": np.broadcast_to(np.log1p(F.sum(axis=(1, 2)))[:, None, None], (T, NI, NJ)).astype(np.float32),
    }


def mua_trong_nam(ngay):
    """sin, cos của ngày trong năm (datetime.date)."""
    g = 2 * math.pi * (ngay.timetuple().tm_yday - 1) / 365.25
    return math.sin(g), math.cos(g)


def toa_do():
    ii, jj = np.meshgrid(np.arange(NI), np.arange(NJ), indexing="ij")
    return (LAT0 + (ii + 0.5) * BUOC).astype(np.float32), (LON0 + (jj + 0.5) * BUOC).astype(np.float32)


def gio_uv(toc_do, huong):
    """Gió từ tốc độ (m/s) và hướng gió thổi tới (độ) ra thành phần u (đông), v (bắc)."""
    r = np.radians(huong)
    return -toc_do * np.sin(r), -toc_do * np.cos(r)
