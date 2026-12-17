"""
GĐ09: tổng kết dữ liệu thật (NRT) theo lượt bay từ các file producer_nrt.py và consumer ghi trong data/app/stream/nrt/.
Chỉ dùng thư viện chuẩn, chạy được cả Windows lẫn WSL.

    python pipeline/tools/tong_ket_nrt.py              # bảng theo lượt bay
    python pipeline/tools/tong_ket_nrt.py --ngan       # vài dòng cho demo_stream.sh trang_thai
    python pipeline/tools/tong_ket_nrt.py --ghi-so-do  # ghi số đo lượt bay chưa ghi vào metrics (giai đoạn 09)

Một lượt bay = một quỹ đạo qua VN (1–2 granule 5 phút). Trễ NASA = chụp xong phần VN -> granule có trên CMR.
Trễ hệ thống = có trên CMR -> ghi cảnh báo (gồm chờ chu kỳ hỏi, tải, Kafka, Spark); chỉ có ở lượt bay producer nhận trực tiếp,
không có ở lượt nạp bù (file đã nằm trên NASA trước khi bật). Trễ xử lý = producer thấy file -> ghi cảnh báo.
"""
import argparse
import datetime as dt
import json
import sys
from collections import defaultdict
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ghi_so_do import file_so_do, ghi  # noqa: E402

VN = dt.timezone(dt.timedelta(hours=7))


def doc(p):
    if not p.exists():
        return []
    ra = []
    for d in p.read_text(encoding="utf-8").splitlines():
        try:
            ra.append(json.loads(d))
        except json.JSONDecodeError:
            pass   # dòng cuối đang ghi dở
    return ra


def gio_vn(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(VN) if s else None


def tb(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def luot_bay(thu_muc):
    granule = doc(thu_muc / "granule.jsonl")
    canh_bao = {}
    for r in doc(thu_muc / "canh_bao.jsonl"):
        if r.get("nguon") != "nrt" or not r.get("trong_vn"):
            continue
        k = (r["quy_dao"], r["o_lat"], r["o_lon"])
        if k not in canh_bao or r["so_diem"] > canh_bao[k]["so_diem"]:
            canh_bao[k] = r
    o = defaultdict(set)
    o_dat = defaultdict(lambda: [0.0, 0, None])   # ô đất liền VN có ngưỡng: cộng dồn để tính tỉ lệ ô vượt P95 của cả lượt
    for r in doc(thu_muc / "o_luot.jsonl"):
        o[r["qd"]].add((r["o_lat"], r["o_lon"]))
        if r.get("trong_vn") and r.get("nguong"):
            x = o_dat[(r["qd"], r["o_lat"], r["o_lon"])]
            x[0] += r["tong_co"]
            x[1] += r["so_diem"]
            x[2] = r["nguong"]
    ra = {}
    for g in granule:
        l = ra.setdefault(g["quy_dao"], {"quy_dao": g["quy_dao"], "granule": [], "so_diem": 0, "so_diem_qa": 0,
                                         "nap_bu": True, "chup": None})
        l["granule"].append(g)
        l["so_diem"] += g["so_diem"]
        l["so_diem_qa"] += g["so_diem_qa"]
        l["nap_bu"] = l["nap_bu"] and g["nap_bu"]
        if g.get("chup_vn_tu") and (l["chup"] is None or g["chup_vn_tu"] < l["chup"]):
            l["chup"] = g["chup_vn_tu"]
    for qd, l in ra.items():
        cb = [r for k, r in canh_bao.items() if k[0] == qd]
        l["so_o"] = len(o.get(qd, ()))
        dat = [v for k, v in o_dat.items() if k[0] == qd]
        l["so_o_dat"] = len(dat)
        l["ti_le_vuot_pct"] = 100 * sum(v[0] / v[1] > v[2] for v in dat) / len(dat) if dat else None
        l["so_canh_bao"] = len(cb)
        l["tre_nasa_phut"] = tb([g["tre_nasa_phut"] for g in l["granule"] if g["so_diem"]])
        l["tre_xu_ly_s"] = tb([r.get("tre_xu_ly_s") for r in cb])
        l["tre_he_thong_s"] = tb([r.get("tre_he_thong_s") for r in cb])
        l["tre_tong_phut"] = None if l["tre_he_thong_s"] is None else tb([r.get("tre_tong_s") for r in cb]) / 60
    return sorted(ra.values(), key=lambda l: l["chup"] or "")


def so(x, nd=1):
    return "-" if x is None else f"{x:,.{nd}f}"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu-muc", default=str(GOC / "data" / "app" / "stream" / "nrt"))
    ap.add_argument("--ngan", action="store_true")
    ap.add_argument("--ghi-so-do", action="store_true")
    a = ap.parse_args()
    thu_muc = Path(a.thu_muc)
    ds = luot_bay(thu_muc)
    tt = json.loads((thu_muc / "trang_thai.json").read_text(encoding="utf-8")) if (thu_muc / "trang_thai.json").exists() else {}
    co_luot = [l for l in ds if l["so_diem"]]
    if a.ngan:
        if tt:
            print(f"Lần hỏi NASA gần nhất: {gio_vn(tt.get('hoi_luc')):%d/%m %H:%M} (giờ VN), {tt.get('so_granule_cmr', '-')} granule trên CMR, "
                  f"đã gửi {tt.get('so_granule_da_gui', '-')}" if tt.get("hoi_luc") else "Chưa hỏi NASA lần nào")
        if co_luot:
            l = co_luot[-1]
            print(f"Lượt bay thật gần nhất: quỹ đạo {l['quy_dao']}, chụp {gio_vn(l['chup']):%d/%m/%Y %H:%M} (giờ VN), "
                  f"{l['so_diem']:,} điểm ảnh, {l['so_canh_bao']} cảnh báo, trễ NASA {so(l['tre_nasa_phut'])} phút"
                  + ("" if l["tre_he_thong_s"] is None else f", trễ hệ thống {so(l['tre_he_thong_s'])} s"))
        ke = tt.get("luot_ke_tiep")
        if ke:
            print(f"Lượt bay kế tiếp (ước tính): quỹ đạo {ke['quy_dao']} chụp khoảng {gio_vn(ke['chup_du_kien']):%d/%m %H:%M} (giờ VN), "
                  f"file thường có trên NASA sau 45–65 phút")
        if tt.get("firms"):
            print(f"FIRMS 24 giờ: {tt['firms']['so_diem']} điểm cháy trong khung, tải lúc {gio_vn(tt['firms']['tai_luc']):%H:%M}")
        if tt.get("loi_cuoi"):
            print(f"Lỗi gần nhất: {tt['loi_cuoi']}")
        return
    print(f"{'quy dao':>7} {'chup (gio VN)':<17} {'gr':>2} {'diem anh':>9} {'qa>0,5':>7} {'o':>5} {'canh bao':>8} "
          f"{'tre NASA':>9} {'xu ly':>7} {'he thong':>9} {'nguon':<8}")
    for l in ds:
        print(f"{l['quy_dao']:>7} {gio_vn(l['chup']):%d/%m/%Y %H:%M} {len(l['granule']):>2} {l['so_diem']:>9,} {l['so_diem_qa']:>7,} "
              f"{l['so_o']:>5,} {l['so_canh_bao']:>8} {so(l['tre_nasa_phut']):>7} ph {so(l['tre_xu_ly_s']):>5} s "
              f"{so(l['tre_he_thong_s']):>7} s {'nap bu' if l['nap_bu'] else 'truc tiep':<8}" if l["chup"] else
              f"{l['quy_dao']:>7} (khong co diem trong khung) {len(l['granule'])} granule")
    if not a.ghi_so_do:
        return
    da_ghi = set()
    f = file_so_do()
    if f.exists():
        for d in f.read_text(encoding="utf-8").splitlines():
            if '"09"' in d and "du_lieu_that" in d:
                r = json.loads(d)
                if r["chi_so"] == "so_canh_bao":
                    da_ghi.add(r["nhan"])
    moi = 0
    for l in co_luot:
        nhan = f"{gio_vn(l['chup']):%Y-%m-%d} qd {l['quy_dao']}"
        if nhan in da_ghi or not l["so_o"]:   # chưa có ô = consumer chưa xử lý xong lượt này
            continue
        pa = "nap_bu" if l["nap_bu"] else "truc_tiep"
        ghi("09", "du_lieu_that", "so_granule", len(l["granule"]), "granule", phuong_an=pa, nhan=nhan)
        ghi("09", "du_lieu_that", "dung_luong_tai", round(sum(g["mb_tai"] for g in l["granule"]), 1), "MB", phuong_an=pa,
            nhan=nhan, ghi_chu="nguyen file NRTI (Harmony khong cat duoc NRTI)")
        ghi("09", "du_lieu_that", "thoi_gian_tai", round(sum(g["giay_tai"] for g in l["granule"]), 1), "s", phuong_an=pa,
            nhan=nhan, ghi_chu="tai tuan tu cac granule cua luot bay")
        ghi("09", "du_lieu_that", "so_diem_anh", l["so_diem"], "diem anh", phuong_an=pa, nhan=nhan, ghi_chu="trong khung VN")
        ghi("09", "du_lieu_that", "so_diem_anh_qa", l["so_diem_qa"], "diem anh", phuong_an=pa, nhan=nhan, ghi_chu="qa > 0,5")
        ghi("09", "du_lieu_that", "so_o", l["so_o"], "o", phuong_an=pa, nhan=nhan, ghi_chu="o 0,1 do co CO qa > 0,5")
        ghi("09", "du_lieu_that", "so_canh_bao", l["so_canh_bao"], "canh bao", phuong_an=pa, nhan=nhan,
            ghi_chu="o >= 50% dat lien VN vuot P95 o-thang")
        if l["ti_le_vuot_pct"] is not None:
            ghi("09", "du_lieu_that", "ti_le_o_vuot_p95", round(l["ti_le_vuot_pct"], 1), "%", phuong_an=pa, nhan=nhan,
                ghi_chu=f"tren {l['so_o_dat']} o >= 50% dat lien VN co CO (P95 o-thang chi ~5% theo dinh nghia)")
        if l["tre_nasa_phut"] is not None:
            ghi("09", "du_lieu_that", "tre_nasa", round(l["tre_nasa_phut"], 1), "phut", phuong_an=pa, nhan=nhan,
                ghi_chu="chup xong phan VN -> co tren CMR")
        if l["tre_xu_ly_s"] is not None:
            ghi("09", "du_lieu_that", "tre_xu_ly", round(l["tre_xu_ly_s"], 1), "s", phuong_an=pa, nhan=nhan,
                ghi_chu="producer thay file -> canh bao (tai, doc, Kafka, Spark)")
        if l["tre_he_thong_s"] is not None:
            ghi("09", "du_lieu_that", "tre_he_thong", round(l["tre_he_thong_s"], 1), "s", phuong_an=pa, nhan=nhan,
                ghi_chu="co tren CMR -> canh bao (gom cho chu ky hoi)")
            ghi("09", "du_lieu_that", "tre_tong", round(l["tre_tong_phut"], 1), "phut", phuong_an=pa, nhan=nhan,
                ghi_chu="ve tinh chup -> canh bao")
        moi += 1
    print(f"Da ghi so do {moi} luot bay moi vao {f}")


if __name__ == "__main__":
    main()
