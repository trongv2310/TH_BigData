"""
GĐ06 producer: phát lại file Sentinel-5P CO đã tải như thể vừa về, mỗi điểm ảnh trong khung VN là 1 bản ghi JSON vào Kafka.
Chạy trong WSL (cần kafka-python, h5py, pandas):

    python3 pipeline/stream/producer_phat_lai.py --thang 2025-03 --toc-do 5000
    python3 pipeline/stream/producer_phat_lai.py --thang 2025-03 --toc-do 200 --lap   # demo: chậm, lặp vô hạn

Bản ghi: {"t": giờ quét UTC, "qd": quỹ đạo, "lat", "lon", "co" (mol/m²), "qa", "u", "v" (gió ECMWF 10 m), "gui": giờ gửi (epoch s),
"nguon": "phat_lai"} (producer_nrt.py gửi cùng schema với "nguon": "nrt" và các mốc giờ thật).
"gui" dùng để consumer tính độ trễ trong hệ thống.
"""
import argparse
import json
import sys
import time
from pathlib import Path

from kafka import KafkaProducer

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "pipeline" / "jobs"))
sys.path.insert(0, str(GOC / "pipeline" / "tools"))
from chuyen_s5p_parquet import doc_mot_file  # noqa: E402
from ghi_so_do import ghi  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thang", default="2025-03")
    ap.add_argument("--topic", default="co_vetinh_s5p")
    ap.add_argument("--bootstrap", default="localhost:9092")
    ap.add_argument("--toc-do", type=float, default=5000, help="ban ghi/giay; 0 = nhanh nhat co the")
    ap.add_argument("--so-file", type=int, default=0, help="chi phat N file dau (0 = ca thang)")
    ap.add_argument("--lap", action="store_true", help="phat lai lien tuc (demo)")
    ap.add_argument("--thi-nghiem", default="")
    ap.add_argument("--phuong-an", default="")
    a = ap.parse_args()
    files = sorted((GOC / "data" / "raw" / "s5p" / a.thang).glob("*.nc"))
    if a.so_file:
        files = files[: a.so_file]
    p = KafkaProducer(bootstrap_servers=a.bootstrap, linger_ms=20, batch_size=256 * 1024, acks=1,
                      value_serializer=lambda v: json.dumps(v, separators=(",", ":")).encode())
    tong, t0 = 0, time.time()
    while True:
        for f in files:
            df = doc_mot_file(f.name, f.read_bytes())
            t_s = df["thoi_gian_utc"].dt.strftime("%Y-%m-%dT%H:%M:%S.%f").str[:23].tolist()
            for i, (lat, lon, co, qa, u, v, qd) in enumerate(zip(df["lat"], df["lon"], df["co"], df["qa"], df["gio_u"],
                                                                   df["gio_v"], df["quy_dao"])):
                p.send(a.topic, {"t": t_s[i], "qd": int(qd), "lat": round(float(lat), 4), "lon": round(float(lon), 4),
                                 "co": float(co), "qa": round(float(qa), 2),
                                 "u": None if u != u else round(float(u), 2), "v": None if v != v else round(float(v), 2),
                                 "gui": time.time(), "nguon": "phat_lai"})
                tong += 1
                if a.toc_do > 0:   # giữ đúng nhịp: chờ nếu gửi nhanh hơn tốc độ đặt
                    du = tong / a.toc_do - (time.time() - t0)
                    if du > 0:
                        time.sleep(du)
            print(f"  {f.name[20:35]} quy dao {df['quy_dao'].iloc[0] if len(df) else '-'}: {len(df):,} ban ghi (tong {tong:,})",
                  flush=True)
        if not a.lap:
            break
    p.flush()
    giay = time.time() - t0
    print(f"KET_QUA producer ban_ghi={tong} giay={giay:.1f} toc_do={tong / giay:.0f}/s", flush=True)
    if a.thi_nghiem:
        ghi("06", a.thi_nghiem, "producer_ban_ghi", tong, "ban ghi", phuong_an=a.phuong_an, nhan=a.thang)
        ghi("06", a.thi_nghiem, "producer_ban_ghi_moi_giay", round(tong / giay, 1), "ban ghi/s", phuong_an=a.phuong_an,
            nhan=a.thang, ghi_chu=f"toc do dat {a.toc_do:g}/s")


if __name__ == "__main__":
    main()
