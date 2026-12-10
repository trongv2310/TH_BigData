"""
GĐ06 consumer: Spark Structured Streaming đọc topic Kafka co_vetinh_s5p, lọc qa > 0,5, gán ô 0,1°, gộp theo quỹ đạo × ô,
so với ngưỡng P95 ô–tháng (GĐ05, HDFS /co_vetinh/output/nguong_p95) và phát cảnh báo.

Mỗi micro-batch (foreachBatch):
  - điểm ảnh thô  -> HDFS /co_vetinh/stream/s5p (Parquet, append)
  - cảnh báo      -> HDFS /co_vetinh/stream/canh_bao, data/app/stream/canh_bao.jsonl, topic co_vetinh_canh_bao
  - số đo batch   -> data/app/stream/so_do_stream.jsonl (+ metrics/so_do.jsonl nếu có --thi-nghiem)

    bash pipeline/infra/spark_nop.sh pipeline/stream/consumer_canh_bao.py --trigger "5 seconds" [--dung-khi-ranh 40]
(spark_nop.sh tự thêm jar Spark–Kafka khi tên job chứa "stream/").
"""
import argparse
import json
import sys
import time
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql import types as T

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "pipeline" / "tools"))
from ghi_so_do import ghi  # noqa: E402

HDFS = "hdfs://localhost:9000/co_vetinh"
SCHEMA = T.StructType([T.StructField("t", T.StringType()), T.StructField("qd", T.IntegerType()),
                       T.StructField("lat", T.DoubleType()), T.StructField("lon", T.DoubleType()),
                       T.StructField("co", T.DoubleType()), T.StructField("qa", T.DoubleType()),
                       T.StructField("u", T.DoubleType()), T.StructField("v", T.DoubleType()),
                       T.StructField("gui", T.DoubleType())])

ap = argparse.ArgumentParser()
ap.add_argument("--trigger", default="5 seconds")
ap.add_argument("--topic", default="co_vetinh_s5p")
ap.add_argument("--bat-dau", default="latest", choices=["latest", "earliest"])
ap.add_argument("--dung-khi-ranh", type=float, default=0, help="dung sau N giay khong co du lieu moi (0 = chay mai)")
ap.add_argument("--thi-nghiem", default="")
ap.add_argument("--phuong-an", default="")
ap.add_argument("--tat-ca-o", action="store_true",
                help="canh bao ca o ngoai VN (bien, nuoc lang gieng); mac dinh chi o >= 50%% dat lien VN nhu batch")
ap.add_argument("--ra", default=str(GOC / "data" / "app" / "stream"), help="thu muc ghi canh_bao.jsonl, so_do_stream.jsonl")
a = ap.parse_args()
APP = Path(a.ra)

spark = SparkSession.builder.appName("co_vetinh_stream_canh_bao").config("spark.sql.shuffle.partitions", "4").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
# ngưỡng P95 ô–tháng (GĐ05) + bảng ô lưới để biết ô nào là đất liền VN (cùng mặt nạ "ty_le_dat_vn >= 0,5" như batch GĐ04–05)
o_luoi = (spark.read.option("header", True).option("inferSchema", True).csv(f"{HDFS}/raw/ranh_gioi/o_luoi_0.1.csv")
          .select("o_lat", "o_lon", "ty_le_dat_vn", "tinh", "vung_trong_tam"))
nguong = F.broadcast(spark.read.parquet(f"{HDFS}/output/nguong_p95")
                     .select("o_lat", "o_lon", "thang_trong_nam", "nguong", "vung")
                     .join(o_luoi, ["o_lat", "o_lon"], "left")
                     .withColumn("trong_vn", F.coalesce(F.col("ty_le_dat_vn"), F.lit(0.0)) >= 0.5).cache())
APP.mkdir(parents=True, exist_ok=True)
TRANG_THAI = {"tong": 0, "canh_bao": 0, "canh_bao_moi_o": 0, "lan_cuoi": time.time(), "batch": 0, "do_tre": []}


def xu_ly(batch, batch_id):
    t0 = time.time()
    d = (batch.select(F.from_json(F.col("value").cast("string"), SCHEMA).alias("r")).select("r.*")
         .withColumn("thoi_gian_utc", F.to_timestamp("t")).cache())
    n = d.count()
    if n == 0:
        d.unpersist()
        return
    d.write.mode("append").parquet(f"{HDFS}/stream/s5p")
    o = (d.where("qa > 0.5")
         .withColumn("o_lat", F.floor((F.col("lat") - 8.2) / 0.1).cast("int"))
         .withColumn("o_lon", F.floor((F.col("lon") - 102.1) / 0.1).cast("int"))
         .withColumn("thang_trong_nam", F.month("thoi_gian_utc"))
         .groupBy("qd", "o_lat", "o_lon", "thang_trong_nam")
         .agg(F.avg("co").alias("co_tb"), F.count(F.lit(1)).alias("so_diem"), F.min("thoi_gian_utc").alias("gio_quet"),
              F.min("gui").alias("gui_som")))
    vuot = o.join(nguong, ["o_lat", "o_lon", "thang_trong_nam"]).where(F.col("co_tb") > F.col("nguong")).cache()
    n_vuot_moi_o = vuot.count()   # kể cả ô biển / nước láng giềng, để so trước–sau khi áp mặt nạ
    cb = ((vuot if a.tat_ca_o else vuot.where("trong_vn"))
          .withColumn("vuot_pct", F.round(100 * (F.col("co_tb") / F.col("nguong") - 1), 1))
          .withColumn("lat_tam", F.round(8.2 + (F.col("o_lat") + 0.5) * 0.1, 3))
          .withColumn("lon_tam", F.round(102.1 + (F.col("o_lon") + 0.5) * 0.1, 3))
          .withColumn("batch", F.lit(batch_id))
          .withColumn("gio_quet_s", F.date_format("gio_quet", "yyyy-MM-dd'T'HH:mm:ss")).cache())   # định dạng trong Spark (múi UTC)
    canh_bao = cb.collect()
    so_o = o.count()
    if canh_bao:
        cb.drop("gui_som", "gio_quet_s").write.mode("append").parquet(f"{HDFS}/stream/canh_bao")
        (cb.select(F.to_json(F.struct("qd", "o_lat", "o_lon", "lat_tam", "lon_tam", "co_tb", "nguong", "vuot_pct", "vung",
                                      "trong_vn", "tinh", "vung_trong_tam",
                                      F.col("gio_quet").cast("string").alias("gio_quet"))).alias("value"))
         .write.format("kafka").option("kafka.bootstrap.servers", "localhost:9092").option("topic", "co_vetinh_canh_bao").save())
    t_xong = time.time()
    with open(APP / "canh_bao.jsonl", "a", encoding="utf-8") as f:
        for r in canh_bao:
            f.write(json.dumps({"thoi_gian_canh_bao": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(t_xong)),
                                "gio_quet_utc": r["gio_quet_s"], "quy_dao": r["qd"],
                                "o_lat": r["o_lat"], "o_lon": r["o_lon"], "lat_tam": r["lat_tam"], "lon_tam": r["lon_tam"],
                                "co_tb": round(r["co_tb"], 5), "nguong": round(r["nguong"], 5), "vuot_pct": r["vuot_pct"],
                                "so_diem": r["so_diem"], "vung": r["vung"], "trong_vn": bool(r["trong_vn"]),
                                "ty_le_dat_vn": r["ty_le_dat_vn"], "tinh": r["tinh"] or "",
                                "vung_trong_tam": r["vung_trong_tam"] or "", "batch": batch_id, "phuong_an": a.phuong_an,
                                "do_tre_s": round(t_xong - r["gui_som"], 2)}, ensure_ascii=False) + "\n")
    tre = d.select((F.lit(t_xong) - F.col("gui")).alias("tre")).agg(
        F.avg("tre").alias("tb"), F.expr("percentile_approx(tre, 0.95)").alias("p95"), F.max("tre").alias("max")).first()
    so_do = {"thoi_diem": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(t_xong)), "batch": batch_id,
             "trigger": a.trigger, "phuong_an": a.phuong_an, "so_ban_ghi": n, "so_o_quy_dao": so_o, "so_canh_bao": len(canh_bao),
             "so_vuot_nguong_moi_o": n_vuot_moi_o, "chi_o_vn": not a.tat_ca_o,
             "giay_xu_ly": round(t_xong - t0, 2), "do_tre_tb_s": round(tre["tb"], 2), "do_tre_p95_s": round(tre["p95"], 2),
             "do_tre_max_s": round(tre["max"], 2)}
    with open(APP / "so_do_stream.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(so_do, ensure_ascii=False) + "\n")
    TRANG_THAI["tong"] += n
    TRANG_THAI["canh_bao"] += len(canh_bao)
    TRANG_THAI["canh_bao_moi_o"] += n_vuot_moi_o
    TRANG_THAI["batch"] += 1
    TRANG_THAI["do_tre"].append((n, tre["tb"], tre["p95"]))
    TRANG_THAI["lan_cuoi"] = time.time()
    print(f"batch {batch_id}: {n:,} ban ghi, {so_o:,} o-quy dao, {len(canh_bao)} canh bao, xu ly {t_xong - t0:.1f}s, "
          f"tre TB {tre['tb']:.1f}s p95 {tre['p95']:.1f}s", flush=True)
    d.unpersist()
    cb.unpersist()
    vuot.unpersist()


nguon = (spark.readStream.format("kafka").option("kafka.bootstrap.servers", "localhost:9092").option("subscribe", a.topic)
         .option("startingOffsets", a.bat_dau).option("failOnDataLoss", "false").load())
q = (nguon.writeStream.foreachBatch(xu_ly).trigger(processingTime=a.trigger)
     .option("checkpointLocation", f"{HDFS}/stream/_checkpoint/{a.phuong_an or 'demo'}_{int(time.time())}").start())
print("STREAM_SAN_SANG", flush=True)
t_bat_dau = time.time()
while q.isActive:
    time.sleep(2)
    if a.dung_khi_ranh and TRANG_THAI["tong"] > 0 and time.time() - TRANG_THAI["lan_cuoi"] > a.dung_khi_ranh:
        q.stop()
tong, tre = TRANG_THAI["tong"], TRANG_THAI["do_tre"]
if tong and a.thi_nghiem:
    tre_tb = sum(n * t for n, t, _ in tre) / tong
    tre_p95 = max(p for _, _, p in tre)
    tg = TRANG_THAI["lan_cuoi"] - t_bat_dau
    print(f"KET_QUA consumer ban_ghi={tong} batch={TRANG_THAI['batch']} canh_bao={TRANG_THAI['canh_bao']} "
          f"tre_tb={tre_tb:.1f}s tre_p95_max={tre_p95:.1f}s", flush=True)
    for chi_so, gt, dv in (("consumer_ban_ghi", tong, "ban ghi"), ("so_batch", TRANG_THAI["batch"], "batch"),
                           ("so_canh_bao", TRANG_THAI["canh_bao"], "canh bao"),
                           ("so_vuot_nguong_moi_o", TRANG_THAI["canh_bao_moi_o"], "o-quy dao"), ("do_tre_tb", round(tre_tb, 2), "s"),
                           ("do_tre_p95_lon_nhat", round(tre_p95, 2), "s")):
        ghi("06", a.thi_nghiem, chi_so, gt, dv, phuong_an=a.phuong_an, ghi_chu=f"trigger {a.trigger}")
spark.stop()
