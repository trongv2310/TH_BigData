"""
Tải Sentinel-5P CO bản OFFL qua NASA Harmony: cắt khung VN + chỉ lấy biến cần (QD-006), một job Harmony cho mỗi tháng.
File về data/raw/s5p/YYYY-MM/. Danh sách theo dõi: data/raw/s5p/danh_sach.jsonl (tháng nào xong thì lần sau bỏ qua).

    python pipeline/thu_thap/tai_s5p.py --tu 2024-01 --den 2025-12
    python pipeline/thu_thap/tai_s5p.py --tu 2024-01 --den 2024-01 --song-song 1
Số đo ghi vào metrics (giai đoạn 02, thí nghiệm tai_s5p, nhãn = tháng).
"""
import argparse
import calendar
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chung import (HARMONY, RAW, cmr_quy_dao, dia_con_trong_gb, ghi, harmony_cho, harmony_gui, kiem_tra_dia,  # noqa: E402
                   link_du_lieu, phien, tai_file)

THU_MUC = RAW / "s5p"
DANH_SACH = THU_MUC / "danh_sach.jsonl"
KHOA = threading.Lock()


def da_xong():
    if not DANH_SACH.exists():
        return set()
    xong = set()
    for d in DANH_SACH.read_text(encoding="utf-8").splitlines():
        bg = json.loads(d)
        if bg.get("trang_thai") == "xong":
            xong.add(bg["thang"])
    return xong


def cac_thang(tu, den):
    y, m = map(int, tu.split("-"))
    y2, m2 = map(int, den.split("-"))
    while (y, m) <= (y2, m2):
        yield f"{y:04d}-{m:02d}"
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def quy_dao_cua(ten):
    m = re.search(r"_(\d{5})_\d{2}_\d{6}_", ten)
    return m.group(1) if m else None


def tai_thang(thang, s, luong_tai, cho_ket=600):
    """Một job Harmony cho cả tháng; tải dần file đã xong. Job đứng yên quá `cho_ket` giây thì
    lấy riêng từng quỹ đạo còn thiếu bằng job lẻ (Harmony hay kẹt ở 1-2 quỹ đạo cuối, gặp ngày 10/12/2026)."""
    y, m = map(int, thang.split("-"))
    tu, den = f"{thang}-01T00:00:00Z", f"{thang}-{calendar.monthrange(y, m)[1]:02d}T23:59:59Z"
    kiem_tra_dia()
    cmr = cmr_quy_dao(tu, den)
    dich = THU_MUC / thang
    t0 = time.time()
    job, thu_lai = harmony_gui(s, [("subset", f'time("{tu}":"{den}")'), ("maxResults", "500")])
    url_job = f"{HARMONY}/jobs/{job['jobID']}"
    da_tai, tong, thu_lai_tai = set(), 0, 0
    tien_do, luc_doi = -1, time.time()
    with ThreadPoolExecutor(luong_tai) as ex:
        while True:
            moi_link = [u for u in link_du_lieu(job) if u not in da_tai]
            for u, (b, n) in zip(moi_link, ex.map(lambda u: tai_file(s, u, dich / u.rsplit("/", 1)[-1]), moi_link)):
                da_tai.add(u); tong += b; thu_lai_tai += n
            if job["status"] not in ("accepted", "running", "running_with_errors", "previewing"):
                break
            if job.get("progress", 0) != tien_do:
                tien_do, luc_doi = job.get("progress", 0), time.time()
            elif time.time() - luc_doi > cho_ket:
                print(f"[{thang}] job dung o {tien_do}% qua {cho_ket}s, chuyen sang tai le phan thieu", flush=True)
                try:   # huỷ job tháng để Harmony không làm trùng với các job lẻ
                    s.post(f"{url_job}/cancel", timeout=60)
                except Exception:  # noqa: BLE001
                    pass
                break
            time.sleep(10)
            try:
                job = s.get(url_job, params={"page_size": 2000}, timeout=60).json()
            except Exception as e:  # noqa: BLE001
                print(f"    loi hoi job: {e}", flush=True)
    giay_job = time.time() - t0
    co_roi = {quy_dao_cua(f.name) for f in dich.glob("*.nc")}
    thieu = [g for g in cmr if quy_dao_cua(g["ten"]) not in co_roi]
    bo_sung, loi_le = 0, []
    for g in thieu:   # tải lẻ quỹ đạo còn thiếu
        try:
            jl, _ = harmony_gui(s, [("granuleId", g["id"])])
            jl, _ = harmony_cho(s, jl, in_moi=300)
            for u in link_du_lieu(jl):
                b, n = tai_file(s, u, dich / u.rsplit("/", 1)[-1]); tong += b; thu_lai_tai += n; bo_sung += 1
            if not link_du_lieu(jl):
                loi_le.append(f"{quy_dao_cua(g['ten'])}: {jl['status']} khong co file ({(jl.get('message') or '')[:60]})")
        except Exception as e:  # noqa: BLE001
            loi_le.append(f"{quy_dao_cua(g['ten'])}: {e}")
    so_file = len(list(dich.glob("*.nc")))
    t2 = time.time()
    bg = {"thang": thang, "trang_thai": "xong" if so_file >= len(cmr) else "thieu",
          "job_id": job["jobID"], "job_trang_thai": job["status"], "so_quy_dao_cmr": len(cmr),
          "so_quy_dao_harmony": job.get("numInputGranules"), "so_file": so_file, "bo_sung_le": bo_sung,
          "mb": round(tong / 2**20, 2), "giay_job": round(giay_job, 1), "giay_ca_thang": round(t2 - t0, 1),
          "thu_lai_gui": thu_lai, "thu_lai_tai": thu_lai_tai, "loi_le": loi_le}
    with KHOA:
        with open(DANH_SACH, "a", encoding="utf-8") as f:
            f.write(json.dumps(bg, ensure_ascii=False) + "\n")
    ghi("02", "tai_s5p", "so_quy_dao_cmr", len(cmr), "quy dao", nhan=thang)
    ghi("02", "tai_s5p", "so_file_tai_duoc", so_file, "file", nhan=thang, ghi_chu=f"job {job['status']}, bo sung le {bo_sung}")
    ghi("02", "tai_s5p", "so_quy_dao_tai_le", bo_sung, "quy dao", nhan=thang)
    ghi("02", "tai_s5p", "dung_luong", bg["mb"], "MB", nhan=thang)
    ghi("02", "tai_s5p", "thoi_gian_job_harmony", bg["giay_job"], "s", nhan=thang)
    ghi("02", "tai_s5p", "thoi_gian_ca_thang", bg["giay_ca_thang"], "s", nhan=thang)
    print(f"[{thang}] {bg['trang_thai']}: CMR {len(cmr)}, co {so_file} file (le {bo_sung}), {bg['mb']} MB, "
          f"{bg['giay_ca_thang']:.0f}s; loi {loi_le}; o dia con {dia_con_trong_gb():.1f} GB", flush=True)
    return bg


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--tu", default="2024-01")
    ap.add_argument("--den", default="2025-12")
    ap.add_argument("--song-song", type=int, default=3, help="so thang gui Harmony cung luc")
    ap.add_argument("--luong-tai", type=int, default=4, help="so luong tai file trong moi thang")
    ap.add_argument("--cho-ket", type=int, default=240, help="giay job thang dung yen truoc khi tai le phan thieu")
    a = ap.parse_args()
    THU_MUC.mkdir(parents=True, exist_ok=True)
    xong = da_xong()
    viec = [t for t in cac_thang(a.tu, a.den) if t not in xong]
    print(f"{len(viec)} thang can tai (bo qua {len(xong)} thang da xong)", flush=True)
    s = phien()
    t0 = time.time()
    with ThreadPoolExecutor(a.song_song) as ex:
        for f in [ex.submit(tai_thang, t, s, a.luong_tai, a.cho_ket) for t in viec]:
            try:
                f.result()
            except Exception as e:  # noqa: BLE001  một tháng lỗi không dừng các tháng khác
                print(f"!! loi: {e}", flush=True)
    print(f"Xong sau {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
