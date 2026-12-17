"""
Hàm dùng chung cho các script thu thập (GĐ02): đường dẫn, token Earthdata, CMR, Harmony, tải file có thử lại.
Token đọc từ %USERPROFILE%/.earthdata_token (hoặc biến EARTHDATA_TOKEN); không bao giờ in ra.
"""
import os
import shutil
import sys
import time
from pathlib import Path

import requests

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "pipeline" / "tools"))
from ghi_so_do import ghi  # noqa: E402,F401

RAW = GOC / "data" / "raw"
UA = "co-vetinh-do-an/0.2"
VN = dict(lon_min=102.1, lat_min=8.2, lon_max=109.5, lat_max=23.4)
S5P_OFFL = "C2087132178-GES_DISC"
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"
HARMONY = "https://harmony.earthdata.nasa.gov"
# biến cần cho bảng s5p_co (KE_HOACH mục 6) + toạ độ/thời gian để l2-subsetter cắt được
BIEN_CAN = [
    "PRODUCT/latitude", "PRODUCT/longitude", "PRODUCT/time_utc", "PRODUCT/delta_time", "PRODUCT/time",
    "PRODUCT/carbonmonoxide_total_column", "PRODUCT/carbonmonoxide_total_column_corrected",
    "PRODUCT/carbonmonoxide_total_column_precision", "PRODUCT/qa_value",
    "PRODUCT/SUPPORT_DATA/INPUT_DATA/eastward_wind", "PRODUCT/SUPPORT_DATA/INPUT_DATA/northward_wind",
]


def token():
    t = os.environ.get("EARTHDATA_TOKEN")
    if not t:
        p = Path.home() / ".earthdata_token"
        if not p.exists():
            sys.exit(f"Chua co token Earthdata ({p}).")
        t = p.read_text(encoding="utf-8-sig").strip()
    return t


def phien(xac_thuc=True):
    s = requests.Session()
    s.headers["User-Agent"] = UA
    if xac_thuc:
        s.headers["Authorization"] = f"Bearer {token()}"
    return s


def dia_con_trong_gb(path=GOC):
    return shutil.disk_usage(path).free / 2**30


def kiem_tra_dia(toi_thieu_gb=5.0):
    con = dia_con_trong_gb()
    if con < toi_thieu_gb + 0.5:
        sys.exit(f"!! O dia chi con {con:.1f} GB (phai giu >= {toi_thieu_gb} GB). Dung lai.")
    return con


def cmr_quy_dao(tu, den, collection=S5P_OFFL):
    """Danh sách granule của collection giao khung VN trong khoảng thời gian (ISO). Trả list dict id, ten, bat_dau, mb, links."""
    bbox = f"{VN['lon_min']},{VN['lat_min']},{VN['lon_max']},{VN['lat_max']}"
    ra, trang = [], 1
    while True:
        r = requests.get(CMR, params={"collection_concept_id": collection, "bounding_box": bbox,
                                      "temporal": f"{tu},{den}", "page_size": 200, "page_num": trang,
                                      "sort_key": "start_date"}, headers={"User-Agent": UA}, timeout=60)
        r.raise_for_status()
        es = r.json()["feed"]["entry"]
        for e in es:
            ra.append({"id": e["id"], "ten": e["title"], "bat_dau": e["time_start"],
                       "mb": float(e.get("granule_size", 0) or 0),
                       "links": [l["href"] for l in e.get("links", []) if l.get("href", "").startswith("https")]})
        if len(es) < 200:
            return ra
        trang += 1


def harmony_gui(s, tham_so, cat_bien=True):
    """Gửi job Harmony (bất đồng bộ), thử lại khi gặp 401/403 EULA giả. Trả về job JSON ban đầu."""
    duong = "parameter_vars" if cat_bien else "all"
    url = f"{HARMONY}/{S5P_OFFL}/ogc-api-coverages/1.0.0/collections/{duong}/coverage/rangeset"
    ts = [("subset", f"lat({VN['lat_min']}:{VN['lat_max']})"), ("subset", f"lon({VN['lon_min']}:{VN['lon_max']})"),
          ("forceAsync", "true")] + list(tham_so)
    if cat_bien:
        ts.append(("variable", ",".join(BIEN_CAN)))
    for lan in range(8):
        r = s.get(url, params=ts, timeout=120)
        if r.status_code not in (401, 403, 429, 500, 502, 503):
            break
        print(f"    Harmony {r.status_code}, thu lai lan {lan + 1} sau {30 * (lan + 1)}s", flush=True)
        time.sleep(30 * (lan + 1))
    r.raise_for_status()
    return r.json(), lan


def harmony_cho(s, job, in_moi=60):
    """Chờ job xong; trả về (job cuối, số giây chờ)."""
    url = f"{HARMONY}/jobs/{job['jobID']}"
    t0, lan_in = time.time(), 0
    while job["status"] in ("accepted", "running", "running_with_errors", "previewing"):
        time.sleep(10)
        try:
            job = s.get(url, params={"page_size": 2000}, timeout=60).json()
        except requests.RequestException as e:
            print(f"    loi hoi trang thai job: {e}", flush=True)
            continue
        if time.time() - lan_in > in_moi:
            print(f"    job {job['jobID'][:8]} {job['status']} {job.get('progress', 0)}% ({time.time() - t0:.0f}s)", flush=True)
            lan_in = time.time()
    return job, time.time() - t0


def link_du_lieu(job):
    return [l["href"] for l in job.get("links", []) if l.get("rel") == "data" and l["href"].startswith("http")]


def tai_file(s, url, dich, so_lan=6):
    """Tải về dich (ghi .part rồi đổi tên). Trả (bytes, số lần thử lại). Bỏ qua nếu đã có."""
    dich = Path(dich)
    if dich.exists() and dich.stat().st_size > 0:
        return dich.stat().st_size, 0
    dich.parent.mkdir(parents=True, exist_ok=True)
    for lan in range(so_lan):
        try:
            with s.get(url, stream=True, timeout=600, allow_redirects=True) as r:
                if r.status_code in (401, 403, 429, 500, 502, 503):
                    raise requests.HTTPError(f"HTTP {r.status_code}")
                r.raise_for_status()
                tam = dich.with_suffix(dich.suffix + ".part")
                with open(tam, "wb") as f:
                    for khuc in r.iter_content(1 << 20):
                        f.write(khuc)
                tam.replace(dich)
            return dich.stat().st_size, lan
        except (requests.RequestException, OSError) as e:
            print(f"    tai loi ({e}), thu lai {lan + 1}/{so_lan}", flush=True)
            time.sleep(15 * (lan + 1))
    raise RuntimeError(f"Khong tai duoc {url}")
