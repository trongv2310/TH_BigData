"""
GĐ09 producer dữ liệu thật: hỏi NASA CMR định kỳ tìm file Sentinel-5P L2 CO bản NRTI qua khung VN, tải file mới,
gửi từng điểm ảnh vào cùng topic `co_vetinh_s5p` (schema như producer_phat_lai.py, thêm trường nguồn và mốc giờ),
và tải điểm cháy FIRMS 24 giờ (file công khai, không cần khoá). Chạy trong WSL (kafka-python, h5py, pandas, requests):

    python3 pipeline/stream/producer_nrt.py                       # hỏi CMR mỗi 10 phút, nạp bù 3 ngày gần nhất
    python3 pipeline/stream/producer_nrt.py --mot-lan             # một vòng rồi thoát (thử)

Harmony không cắt được bản NRTI (capabilities của collection: subsetting = false), nên tải nguyên file (~15–35 MB) rồi cắt
khung VN khi đọc (cùng hàm doc_mot_file của GĐ03).

Bản ghi Kafka thêm vào schema phát lại:
  "nguon": "nrt", "gr": tên granule, "t_cmr": lúc granule có trên CMR (epoch s), "t_ph": lúc producer thấy granule,
  "bu": true nếu là nạp bù lúc khởi động (granule đã có trên CMR trước khi producer bật).
Ghi ra data/app/stream/nrt/: granule.jsonl (granule đã gửi, cũng là danh sách chống gửi trùng), trang_thai.json,
firms_24h.json. File gốc: data/raw/s5p_nrt/YYYY-MM-DD/, data/raw/firms_nrt/.
Token Earthdata đọc từ $EARTHDATA_TOKEN_FILE, ~/.earthdata_token hoặc /mnt/c/Users/*/.earthdata_token; không in ra.
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "pipeline" / "jobs"))
sys.path.insert(0, str(GOC / "pipeline" / "thu_thap"))
from chuyen_s5p_parquet import VN, doc_mot_file  # noqa: E402
from chung import UA, tai_file  # noqa: E402

CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"
NRT = "S5P_L2__CO_____HiR_NRT"
FIRMS = "https://firms.modaps.eosdis.nasa.gov/data/active_fire/"
FIRMS_NGUON = {"VIIRS NOAA-20": "noaa-20-viirs-c2/csv/J1_VIIRS_C2_SouthEast_Asia_24h.csv",
               "VIIRS NOAA-21": "noaa-21-viirs-c2/csv/J2_VIIRS_C2_SouthEast_Asia_24h.csv",
               "VIIRS S-NPP": "suomi-npp-viirs-c2/csv/SUOMI_VIIRS_C2_SouthEast_Asia_24h.csv",
               "MODIS": "modis-c6.1/csv/MODIS_C6_1_SouthEast_Asia_24h.csv"}
KHUNG_FIRMS = (8.2, 23.4, 102.1, 109.5)   # cùng khung lưới CO
TEN = re.compile(r"_(\d{8}T\d{6})_(\d{8}T\d{6})_(\d{5})_\d{2}_\d{6}_(\d{8}T\d{6})\.nc$")


def epoch(chuoi):
    """'2026-12-17T06:13:04.000Z' hoặc '20261217T064231' -> epoch giây (UTC)."""
    if "T" in chuoi and "-" not in chuoi:
        return dt.datetime.strptime(chuoi, "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc).timestamp()
    return dt.datetime.fromisoformat(chuoi.replace("Z", "+00:00")).timestamp()


def iso(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def phien_nasa():
    ung_vien = [os.environ.get("EARTHDATA_TOKEN_FILE", ""), str(Path.home() / ".earthdata_token")]
    ung_vien += sorted(str(p) for p in Path("/mnt/c/Users").glob("*/.earthdata_token")) if Path("/mnt/c/Users").exists() else []
    p = next((Path(c) for c in ung_vien if c and Path(c).is_file() and Path(c).stat().st_size > 0), None)
    if not p:
        sys.exit("!! Chua co token Earthdata (~/.earthdata_token hoac EARTHDATA_TOKEN_FILE).")
    s = requests.Session()
    s.headers["User-Agent"] = UA
    s.headers["Authorization"] = f"Bearer {p.read_text(encoding='utf-8-sig').strip()}"
    return s


def hoi_cmr(tu):
    """Granule NRTI giao khung VN có giờ chụp từ `tu` (epoch) tới nay, cũ trước mới sau."""
    r = requests.get(CMR, params={"short_name": NRT, "bounding_box": f"{VN['lon_min']},{VN['lat_min']},{VN['lon_max']},{VN['lat_max']}",
                                  "temporal": f"{iso(tu)},", "page_size": 200, "sort_key": "start_date"},
                     headers={"User-Agent": UA}, timeout=60)
    r.raise_for_status()
    ra = []
    for e in r.json()["feed"]["entry"]:
        ten = e["title"].split(":")[-1]
        m = TEN.search(ten)
        link = next((l["href"] for l in e.get("links", []) if l.get("href", "").startswith("https")
                     and l["href"].endswith(".nc") and "/data/" in l["href"]), None)
        if not m or not link:
            continue
        ra.append({"ten": ten, "quy_dao": int(m.group(3)), "bat_dau": e["time_start"], "ket_thuc": e["time_end"],
                   "san_xuat": iso(epoch(m.group(4))), "cmr": e["updated"], "mb": round(float(e.get("granule_size") or 0), 1),
                   "link": link})
    return ra


def luot_ke_tiep(ds, bay_gio):
    """Ước lượng lượt bay kế tiếp qua VN từ các granule CMR: chu kỳ quỹ đạo khớp từ dữ liệu, chỉ nhận quỹ đạo có giờ
    trong ngày (UTC) nằm trong khoảng giờ các lượt đã thấy qua VN ± 10 phút."""
    dau = {}
    for g in ds:
        dau[g["quy_dao"]] = min(dau.get(g["quy_dao"], 9e18), epoch(g["bat_dau"]))
    if len(dau) < 2:
        return None
    qd = sorted(dau)
    chu_ky = (dau[qd[-1]] - dau[qd[0]]) / (qd[-1] - qd[0])   # ~101,5 phút
    gio = [(dau[q] % 86400) for q in qd]
    thap, cao = min(gio) - 600, max(gio) + 600
    for k in range(1, 40):
        t = dau[qd[-1]] + k * chu_ky
        if t > bay_gio - 1800 and thap <= t % 86400 <= cao:
            return {"quy_dao": qd[-1] + k, "chup_du_kien": iso(t), "chu_ky_phut": round(chu_ky / 60, 2),
                    "can_cu": f"{len(qd)} quy dao NRTI qua VN tu {iso(dau[qd[0]])[:10]}, gio qua VN {iso(thap)[11:16]}-{iso(cao)[11:16]} UTC"}
    return None


def doc_jsonl(p):
    if not p.exists():
        return []
    return [json.loads(d) for d in p.read_text(encoding="utf-8").splitlines() if d.strip()]


def ghi_json(p, du_lieu):
    tam = p.with_suffix(".tmp")
    tam.write_text(json.dumps(du_lieu, ensure_ascii=False, indent=1), encoding="utf-8")
    tam.replace(p)


def tai_firms(thu_muc_raw, ra):
    """Tải 4 file FIRMS 24 giờ Đông Nam Á, giữ điểm trong khung VN. Trả số điểm."""
    s = requests.Session()
    s.headers["User-Agent"] = UA
    diem, nguon = [], {}
    for ten, duong in FIRMS_NGUON.items():
        try:
            r = s.get(FIRMS + duong, timeout=120)
            r.raise_for_status()
        except requests.RequestException as e:
            nguon[ten] = {"loi": str(e)[:120]}
            continue
        (thu_muc_raw / duong.rsplit("/", 1)[-1]).write_bytes(r.content)
        dem = 0
        for d in csv.DictReader(io.StringIO(r.text)):
            try:
                lat, lon = float(d["latitude"]), float(d["longitude"])
            except (KeyError, ValueError):
                continue
            if KHUNG_FIRMS[0] <= lat <= KHUNG_FIRMS[1] and KHUNG_FIRMS[2] <= lon <= KHUNG_FIRMS[3]:
                gio = d.get("acq_time", "0000").zfill(4)
                diem.append([round(lat, 4), round(lon, 4), f"{d['acq_date']}T{gio[:2]}:{gio[2:]}:00Z", ten,
                             d.get("confidence", ""), float(d.get("frp") or 0)])
                dem += 1
        nguon[ten] = {"so_diem": dem, "cap_nhat_file": r.headers.get("Last-Modified", "")}
    diem.sort(key=lambda d: d[2])
    ghi_json(ra, {"tai_luc": iso(time.time()), "nguon": nguon, "so_diem": len(diem),
                  "cot": ["lat", "lon", "gio_chup_utc", "ve_tinh", "do_tin_cay", "frp_mw"], "diem": diem})
    return len(diem), nguon


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="co_vetinh_s5p")
    ap.add_argument("--bootstrap", default="localhost:9092")
    ap.add_argument("--chu-ky", type=int, default=600, help="giay giua hai lan hoi CMR")
    ap.add_argument("--chu-ky-firms", type=int, default=1800, help="giay giua hai lan tai FIRMS 24 gio")
    ap.add_argument("--nap-bu-ngay", type=float, default=3, help="luc khoi dong, gui cac luot bay N ngay gan nhat")
    ap.add_argument("--mot-lan", action="store_true", help="hoi mot vong roi thoat")
    ap.add_argument("--ra", default=str(GOC / "data" / "app" / "stream" / "nrt"))
    a = ap.parse_args()
    from kafka import KafkaProducer

    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    raw = GOC / "data" / "raw" / "s5p_nrt"
    raw_firms = GOC / "data" / "raw" / "firms_nrt"
    raw_firms.mkdir(parents=True, exist_ok=True)
    so_granule = ra / "granule.jsonl"
    da_gui = {g["ten"] for g in doc_jsonl(so_granule)}
    s = phien_nasa()
    p = KafkaProducer(bootstrap_servers=a.bootstrap, linger_ms=20, batch_size=256 * 1024, acks=1,
                      value_serializer=lambda v: json.dumps(v, separators=(",", ":")).encode())
    t_bat = time.time()
    tt = {"che_do": "nrt", "pid": os.getpid(), "bat_luc": iso(t_bat), "chu_ky_s": a.chu_ky, "nap_bu_ngay": a.nap_bu_ngay,
          "so_lan_hoi": 0, "loi_cuoi": None}
    lan_firms, vong = 0.0, 0
    print(f"producer NRT bat: chu ky {a.chu_ky}s, nap bu {a.nap_bu_ngay:g} ngay, da gui truoc do {len(da_gui)} granule", flush=True)
    while True:
        vong += 1
        bay_gio = time.time()
        if bay_gio - lan_firms >= a.chu_ky_firms:
            try:
                n_chay, nguon = tai_firms(raw_firms, ra / "firms_24h.json")
                tt["firms"] = {"tai_luc": iso(time.time()), "so_diem": n_chay}
                chi_tiet = ", ".join(f"{k} {v.get('so_diem', 'loi')}" for k, v in nguon.items())
                print(f"  FIRMS 24h: {n_chay} diem trong khung VN ({chi_tiet})", flush=True)
            except Exception as e:  # noqa: BLE001  FIRMS lỗi không dừng phần S5P
                tt["loi_cuoi"] = f"{iso(time.time())} FIRMS: {str(e)[:150]}"
            lan_firms = bay_gio
        try:
            # một lần hỏi lấy cả lịch sử NASA còn giữ (~7 ngày) để ước tính lượt kế tiếp; chỉ gửi granule trong N ngày gần nhất
            lich_su = hoi_cmr(bay_gio - 16 * 86400)
            ds = [g for g in lich_su if epoch(g["bat_dau"]) >= bay_gio - a.nap_bu_ngay * 86400]
            tt["so_lan_hoi"] += 1
            tt["hoi_luc"] = iso(bay_gio)
            tt["so_granule_cmr"] = len(ds)
        except requests.RequestException as e:
            ds, lich_su = [], []
            tt["loi_cuoi"] = f"{iso(bay_gio)} CMR: {str(e)[:150]}"
            print(f"  !! loi hoi CMR: {e}", flush=True)
        moi = [g for g in ds if g["ten"] not in da_gui]
        for g in moi:
            t_ph = time.time()
            nap_bu = epoch(g["cmr"]) < t_bat   # đã có trên CMR trước khi producer bật
            dich = raw / g["bat_dau"][:10] / g["ten"]
            try:
                b, thu_lai = tai_file(s, g["link"], dich)
            except Exception as e:  # noqa: BLE001
                tt["loi_cuoi"] = f"{iso(time.time())} tai {g['ten'][20:35]}: {str(e)[:120]}"
                print(f"  !! khong tai duoc {g['ten']}: {e}", flush=True)
                continue
            t_tai = time.time()
            df = doc_mot_file(g["ten"], dich.read_bytes())
            t_s = df["thoi_gian_utc"].dt.strftime("%Y-%m-%dT%H:%M:%S.%f").str[:23].tolist()
            t_cmr = epoch(g["cmr"])
            for i, (lat, lon, co, qa, u, v, qd) in enumerate(zip(df["lat"], df["lon"], df["co"], df["qa"], df["gio_u"],
                                                                   df["gio_v"], df["quy_dao"])):
                p.send(a.topic, {"t": t_s[i], "qd": int(qd), "lat": round(float(lat), 4), "lon": round(float(lon), 4),
                                 "co": float(co), "qa": round(float(qa), 2),
                                 "u": None if u != u else round(float(u), 2), "v": None if v != v else round(float(v), 2),
                                 "gui": time.time(), "nguon": "nrt", "gr": g["ten"], "t_cmr": t_cmr, "t_ph": t_ph,
                                 "bu": nap_bu})
            p.flush()
            t_gui = time.time()
            chup = (df["thoi_gian_utc"].min(), df["thoi_gian_utc"].max()) if len(df) else (None, None)
            ban_ghi = {**{k: g[k] for k in ("ten", "quy_dao", "bat_dau", "ket_thuc", "san_xuat", "cmr", "mb")},
                       "chup_vn_tu": chup[0].strftime("%Y-%m-%dT%H:%M:%SZ") if chup[0] is not None else None,
                       "chup_vn_den": chup[1].strftime("%Y-%m-%dT%H:%M:%SZ") if chup[1] is not None else None,
                       "phat_hien": iso(t_ph), "tai_xong": iso(t_tai), "gui_xong": iso(t_gui), "nap_bu": nap_bu,
                       "so_diem": len(df), "so_diem_qa": int((df["qa"] > 0.5).sum()), "mb_tai": round(b / 2**20, 1),
                       "giay_tai": round(t_tai - t_ph, 1), "giay_doc_gui": round(t_gui - t_tai, 1), "thu_lai_tai": thu_lai}
            # trễ NASA: từ lúc chụp xong phần VN tới lúc có trên CMR; chưa tính được nếu granule không có điểm trong khung
            ket_thuc_vn = epoch(ban_ghi["chup_vn_den"]) if ban_ghi["chup_vn_den"] else epoch(g["ket_thuc"])
            ban_ghi["tre_san_xuat_phut"] = round((epoch(g["san_xuat"]) - ket_thuc_vn) / 60, 1)
            ban_ghi["tre_nasa_phut"] = round((t_cmr - ket_thuc_vn) / 60, 1)
            ban_ghi["cho_phat_hien_phut"] = None if nap_bu else round((t_ph - t_cmr) / 60, 1)
            with open(so_granule, "a", encoding="utf-8") as f:
                f.write(json.dumps(ban_ghi, ensure_ascii=False) + "\n")
            da_gui.add(g["ten"])
            tt["granule_moi_nhat"] = ban_ghi
            print(f"  {g['ten'][20:35]} qd {g['quy_dao']}: {len(df):,} diem trong khung ({ban_ghi['so_diem_qa']:,} qa>0,5), "
                  f"tai {ban_ghi['giay_tai']}s, tre NASA {ban_ghi['tre_nasa_phut']} phut{' (nap bu)' if nap_bu else ''}", flush=True)
        tt["so_granule_da_gui"] = len(da_gui)
        tt["luot_ke_tiep"] = luot_ke_tiep(lich_su or doc_jsonl(so_granule), time.time()) or tt.get("luot_ke_tiep")
        tt["hoi_ke_tiep"] = iso(bay_gio + a.chu_ky)
        tt["cap_nhat"] = iso(time.time())
        ghi_json(ra / "trang_thai.json", tt)
        if vong == 1:
            print(f"NRT_SAN_SANG granule_cmr={len(ds)} moi={len(moi)} da_gui={len(da_gui)}", flush=True)
        if a.mot_lan:
            break
        time.sleep(max(5, a.chu_ky - (time.time() - bay_gio)))
    p.flush()


if __name__ == "__main__":
    main()
