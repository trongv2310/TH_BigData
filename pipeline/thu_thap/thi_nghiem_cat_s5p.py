"""
Thí nghiệm GĐ02 `cat_s5p`: cùng 3 quỹ đạo, so 3 cách lấy dữ liệu S5P CO.
  A_cat_khung      Harmony cắt khung VN, giữ mọi biến (cách đã dùng lúc khảo sát)
  B_cat_khung_bien Harmony cắt khung VN + chỉ lấy biến cần (chung.BIEN_CAN)
  C_nguyen_file    tải nguyên file toàn cầu từ GES DISC (xoá ngay sau khi đo)
Đo: MB mỗi quỹ đạo, giây từ lúc gửi yêu cầu tới lúc file nằm trên đĩa, số điểm ảnh trong khung có giá trị CO (phải bằng nhau).
    python pipeline/thu_thap/thi_nghiem_cat_s5p.py [--ngay 2024-03-10]
"""
import argparse
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chung import GOC, cmr_quy_dao, ghi, harmony_cho, harmony_gui, kiem_tra_dia, link_du_lieu, phien, tai_file  # noqa: E402

sys.path.insert(0, str(GOC / "pipeline" / "tools"))
from kiem_ke_du_lieu import dem_diem_anh  # noqa: E402

THU_MUC = GOC / "data" / "thi_nghiem" / "cat_s5p"


def qua_harmony(s, g, cat_bien, dich):
    t0 = time.time()
    job, thu_lai = harmony_gui(s, [("granuleId", g["id"])], cat_bien=cat_bien)
    job, _ = harmony_cho(s, job)
    if job["status"] != "successful":
        raise RuntimeError(f"job {job['jobID']} {job['status']}: {job.get('message')}")
    tong, files = 0, []
    for url in link_du_lieu(job):
        b, _ = tai_file(s, url, dich / url.rsplit("/", 1)[-1])
        tong += b
        files.append(dich / url.rsplit("/", 1)[-1])
    return tong, time.time() - t0, files, thu_lai


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--ngay", default="2024-03-10")
    ap.add_argument("--so-quy-dao", type=int, default=3)
    a = ap.parse_args()
    kiem_tra_dia()
    gs = cmr_quy_dao(f"{a.ngay}T00:00:00Z", f"{a.ngay[:8]}{int(a.ngay[8:]) + 3:02d}T23:59:59Z")[: a.so_quy_dao]
    s = phien()
    for g in gs:
        quy_dao = g["ten"].split("_")[-4] if "_" in g["ten"] else g["id"]
        print(f"\n== {g['ten']} (CMR {g['mb']:.0f} MB)", flush=True)
        kq = {}
        for pa, cat_bien in (("A_cat_khung", False), ("B_cat_khung_bien", True)):
            b, giay, files, thu_lai = qua_harmony(s, g, cat_bien, THU_MUC / pa)
            diem = sum(dem_diem_anh(f)[1] for f in files)
            kq[pa] = (b, giay, diem, thu_lai)
        url = next(u for u in g["links"] if u.endswith(".nc"))
        t0 = time.time()
        b, thu_lai = tai_file(s, url, THU_MUC / "C_nguyen_file" / url.rsplit("/", 1)[-1])
        giay = time.time() - t0
        f = THU_MUC / "C_nguyen_file" / url.rsplit("/", 1)[-1]
        kq["C_nguyen_file"] = (b, giay, dem_diem_anh(f)[1], thu_lai)
        f.unlink()  # file toàn cầu ~230 MB: đo xong xoá ngay
        for pa, (b, giay, diem, thu_lai) in kq.items():
            print(f"  {pa:<18} {b / 2**20:8.2f} MB  {giay:7.1f} s  {diem:>7,} diem anh co gia tri  thu lai {thu_lai}")
            ghi("02", "cat_s5p", "mb_moi_quy_dao", round(b / 2**20, 3), "MB", phuong_an=pa, ghi_chu=f"quy dao {quy_dao}")
            ghi("02", "cat_s5p", "giay_moi_quy_dao", round(giay, 1), "s", phuong_an=pa, ghi_chu=f"quy dao {quy_dao}")
            ghi("02", "cat_s5p", "diem_anh_co_gia_tri", diem, "diem anh", phuong_an=pa, nhan=quy_dao)
    shutil.rmtree(THU_MUC / "C_nguyen_file", ignore_errors=True)
    print("\n=> Da ghi so do giai doan 02, thi nghiem cat_s5p")


if __name__ == "__main__":
    main()
