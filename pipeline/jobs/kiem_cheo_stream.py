"""
GĐ06, kiểm chéo: cảnh báo do streaming phát ra có trùng với cảnh báo tính bằng batch trên cùng dữ liệu không.

- Stream: lấy cảnh báo của một lần phát lại trong data/app/stream/thi_nghiem/canh_bao.jsonl (mặc định lần 1 = trigger 5 s).
  File chứa 3 lần chạy nối nhau; mỗi lần chạy mới thì số batch quay về nhỏ, dùng chỗ đó để tách.
- Batch: s5p_co cùng tháng, qa > 0,5, gộp theo quỹ đạo × ô 0,1°, so với ngưỡng P95 ô–tháng (y hệt logic consumer nhưng gộp đủ cả quỹ đạo).
So theo khoá (quỹ đạo, o_lat, o_lon). Ghi metrics giai đoạn 06, thí nghiệm kiem_cheo_stream; bảng theo ngày ra
data/app/stream/kiem_cheo_ngay.json và data/ket_qua/gd06/kiem_cheo_ngay.csv.

    bash pipeline/infra/spark_nop.sh pipeline/jobs/kiem_cheo_stream.py [--lan 1] [--thang 2025-03]
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "pipeline" / "tools"))
from ghi_so_do import ghi  # noqa: E402

HDFS = "hdfs://localhost:9000/co_vetinh"
TEN_LAN = {1: "trigger_5s", 2: "trigger_30s", 3: "toi_da_5s"}

ap = argparse.ArgumentParser()
ap.add_argument("--canh-bao", default=str(GOC / "data" / "app" / "stream" / "thi_nghiem" / "canh_bao.jsonl"))
ap.add_argument("--lan", type=int, default=1)
ap.add_argument("--thang", default="2025-03")
ap.add_argument("--ten", default="", help="ten phuong an ghi vao metrics")
a = ap.parse_args()

# 1. cảnh báo stream của lần chạy được chọn
lan, truoc, stream = 1, -1, []
for dong in open(a.canh_bao, encoding="utf-8"):
    r = json.loads(dong)
    if r["batch"] < truoc:
        lan += 1
    truoc = r["batch"]
    if lan == a.lan:
        stream.append(r)
S = {(r["quy_dao"], r["o_lat"], r["o_lon"]) for r in stream}
ngay_cua = {(r["quy_dao"], r["o_lat"], r["o_lon"]): r["gio_quet_utc"][:10] for r in stream}
so_dong_trung_khoa = len(stream) - len(S)

# 2. cảnh báo tính bằng batch
spark = SparkSession.builder.appName("co_vetinh_kiem_cheo_stream").getOrCreate()
y, m = map(int, a.thang.split("-"))
nguong = spark.read.parquet(f"{HDFS}/output/nguong_p95").select("o_lat", "o_lon", "thang_trong_nam", "nguong")
o = (spark.read.parquet(f"{HDFS}/s5p_co")
     .where((F.year("date") == y) & (F.month("date") == m) & (F.col("qa") > 0.5))
     .withColumn("o_lat", F.floor((F.col("lat") - 8.2) / 0.1).cast("int"))
     .withColumn("o_lon", F.floor((F.col("lon") - 102.1) / 0.1).cast("int"))
     .withColumn("thang_trong_nam", F.month("thoi_gian_utc"))
     .groupBy("quy_dao", "o_lat", "o_lon", "thang_trong_nam")
     .agg(F.avg("co").alias("co_tb"), F.min(F.date_format("thoi_gian_utc", "yyyy-MM-dd")).alias("ngay")))
tong_o_quy_dao = o.count()
b = o.join(nguong, ["o_lat", "o_lon", "thang_trong_nam"]).where(F.col("co_tb") > F.col("nguong")).select(
    "quy_dao", "o_lat", "o_lon", "ngay").collect()
B = {(r["quy_dao"], r["o_lat"], r["o_lon"]) for r in b}
for r in b:
    ngay_cua.setdefault((r["quy_dao"], r["o_lat"], r["o_lon"]), r["ngay"])

# 3. so sánh, hai cách: mọi ô trong khung, và chỉ ô có >= 50% đất liền VN (mặt nạ của batch GĐ04–05)
o_vn = {(r["o_lat"], r["o_lon"]) for r in spark.read.option("header", True).option("inferSchema", True)
        .csv(f"{HDFS}/raw/ranh_gioi/o_luoi_0.1.csv").where("ty_le_dat_vn >= 0.5").select("o_lat", "o_lon").collect()}
pa = a.ten or TEN_LAN.get(a.lan, f"lan_{a.lan}")
S_vn = {k for k in S if (k[1], k[2]) in o_vn}
ngoai_vn = 100 * (1 - len(S_vn) / max(len(S), 1))
print(f"Canh bao stream ngoai dat lien VN: {len(S) - len(S_vn):,}/{len(S):,} ({ngoai_vn:.1f}%)", flush=True)
ghi("06", "kiem_cheo_stream", "ty_le_canh_bao_ngoai_vn", round(ngoai_vn, 2), "%", phuong_an=pa, nhan=a.thang,
    ghi_chu="o co < 50% dat lien VN (bien, nuoc lang gieng)")
for cach, s_, b_ in (("tat_ca_o", S, B), ("chi_vn", S_vn, {k for k in B if (k[1], k[2]) in o_vn})):
    chung = s_ & b_
    ty_le_batch = 100 * len(chung) / max(len(b_), 1)      # batch báo, stream cũng báo
    ty_le_stream = 100 * len(chung) / max(len(s_), 1)     # stream báo, batch cũng báo
    jaccard = 100 * len(chung) / max(len(s_ | b_), 1)
    print(f"KET_QUA {pa} {cach} thang {a.thang}: o-quy dao batch {tong_o_quy_dao:,}; canh bao batch {len(b_):,}, "
          f"stream {len(s_):,}, chung {len(chung):,}; khop/batch {ty_le_batch:.2f}%, khop/stream {ty_le_stream:.2f}%, "
          f"Jaccard {jaccard:.2f}%", flush=True)
    for chi_so, gt, dv in (("canh_bao_batch", len(b_), "o-quy dao"), ("canh_bao_stream", len(s_), "o-quy dao"),
                           ("canh_bao_chung", len(chung), "o-quy dao"), ("ty_le_khop_theo_batch", round(ty_le_batch, 2), "%"),
                           ("ty_le_khop_theo_stream", round(ty_le_stream, 2), "%"), ("jaccard", round(jaccard, 2), "%")):
        ghi("06", "kiem_cheo_stream", chi_so, gt, dv, phuong_an=f"{pa}_{cach}", nhan=a.thang,
            ghi_chu="khoa (quy dao, o_lat, o_lon); batch = s5p_co cung thang, cung nguong P95")
ghi("06", "kiem_cheo_stream", "dong_stream_trung_khoa", so_dong_trung_khoa, "dong", phuong_an=pa, nhan=a.thang)
S, B = S_vn, {k for k in B if (k[1], k[2]) in o_vn}   # bảng theo ngày dùng mặt nạ VN
dem = defaultdict(lambda: [0, 0, 0])
for k in S | B:
    d = dem[ngay_cua[k]]
    d[0] += k in B
    d[1] += k in S
    d[2] += k in S and k in B
bang = pd.DataFrame([{"ngay": n, "canh_bao_batch": v[0], "canh_bao_stream": v[1], "chung": v[2],
                      "ty_le_khop_theo_batch": round(100 * v[2] / v[0], 2) if v[0] else None} for n, v in sorted(dem.items())])
(GOC / "data" / "ket_qua" / "gd06").mkdir(parents=True, exist_ok=True)
bang.to_csv(GOC / "data" / "ket_qua" / "gd06" / f"kiem_cheo_ngay_{pa}.csv", index=False)
bang.to_json(GOC / "data" / "app" / "stream" / "kiem_cheo_ngay.json", orient="records", force_ascii=False)   # lần chạy sau ghi đè
co_dl = bang.dropna(subset=["ty_le_khop_theo_batch"])
print(f"  theo ngay: {len(bang)} ngay, ty le khop theo batch thap nhat {co_dl['ty_le_khop_theo_batch'].min():.1f}%, "
      f"trung vi {co_dl['ty_le_khop_theo_batch'].median():.1f}%", flush=True)
print(bang.head(40).to_string(index=False), flush=True)
spark.stop()
