"""
GĐ03: chuyển FIRMS (CSV) và Open-Meteo (JSON) trên HDFS thành Parquet.

  firms  : /co_vetinh/raw/firms/*.csv -> /co_vetinh/firms/year=YYYY/
           VIIRS và MODIS khác tên cột, gộp về một lược đồ chung; thêm ngày giờ VN (UTC+7) để ghép theo ngày ở GĐ04.
  weather: /co_vetinh/raw/open_meteo/thoi_tiet_0.5/*.json -> /co_vetinh/weather/  (mỗi file 1 điểm, mảng theo giờ -> 1 dòng/giờ)
  cams   : /co_vetinh/raw/open_meteo/cams_1/*.json        -> /co_vetinh/cams_co/

    spark-submit ... pipeline/jobs/chuyen_firms_weather.py --nguon firms|weather|cams [--phan-vung thang|date]
"""
import argparse
import sys
import time
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

HDFS = "hdfs://localhost:9000/co_vetinh"


def firms(spark):
    tho = spark.read.option("header", True).csv(f"{HDFS}/raw/firms/*.csv").withColumn("tep", F.input_file_name())
    # VIIRS: bright_ti4, confidence l/n/h; MODIS: brightness, confidence 0-100 -> quy về l/n/h như VIIRS
    cot_sang = F.coalesce(F.col("bright_ti4"), F.col("brightness")) if "brightness" in tho.columns else F.col("bright_ti4")
    tin_cay = F.when(F.col("confidence").rlike("^[0-9]+$"),
                     F.when(F.col("confidence").cast("int") < 30, "l").when(F.col("confidence").cast("int") <= 80, "n")
                     .otherwise("h")).otherwise(F.col("confidence"))
    tg = F.to_timestamp(F.concat_ws(" ", "acq_date", F.lpad("acq_time", 4, "0")), "yyyy-MM-dd HHmm")
    bang = tho.select(
        F.col("latitude").cast("double").alias("lat"), F.col("longitude").cast("double").alias("lon"),
        tg.alias("thoi_gian_utc"),
        F.to_date(F.from_utc_timestamp(tg, "Asia/Ho_Chi_Minh")).alias("ngay_vn"),
        F.col("satellite").alias("ve_tinh"), F.col("instrument").alias("cam_bien"),
        tin_cay.alias("do_tin_cay"), F.col("frp").cast("double").alias("frp"),
        cot_sang.cast("double").alias("nhiet_do_sang"), F.col("daynight").alias("ngay_dem"),
        F.col("type").cast("int").alias("loai"),
        F.regexp_extract("tep", r"/([a-z0-9-]+)_\d{4}_Vietnam\.csv$", 1).alias("nguon"),
        F.year(tg).alias("year"))
    bang.repartition("year").write.mode("overwrite").partitionBy("year").parquet(f"{HDFS}/firms")
    return f"{HDFS}/firms"


def open_meteo(spark, thu_muc, ra, phan_vung):
    tho = spark.read.option("multiLine", True).json(f"{HDFS}/raw/open_meteo/{thu_muc}/*.json")
    bien = [c for c in tho.select("hourly.*").columns if c != "time"]
    zip_cot = F.arrays_zip(*[F.col(f"hourly.{c}").alias(c) for c in ["time"] + bien])
    bang = (tho.select("diem_luoi.ma", "diem_luoi.lat", "diem_luoi.lon", "diem_luoi.o_lat", "diem_luoi.o_lon",
                       F.explode(zip_cot).alias("h"))
            .select(F.col("ma").alias("ma_diem"), "lat", "lon", "o_lat", "o_lon",
                    F.to_timestamp("h.time", "yyyy-MM-dd'T'HH:mm").alias("thoi_gian_utc"),
                    *[F.col(f"h.{c}").cast("float").alias(c) for c in bien]))
    if phan_vung == "thang":
        bang = bang.withColumn("thang", F.date_format("thoi_gian_utc", "yyyy-MM"))
    else:
        bang = bang.withColumn("date", F.to_date("thoi_gian_utc"))
    k = "thang" if phan_vung == "thang" else "date"
    bang.repartition(k).write.mode("overwrite").partitionBy(k).parquet(ra)
    return ra


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nguon", choices=["firms", "weather", "cams"], required=True)
    ap.add_argument("--phan-vung", choices=["thang", "date"], default="thang")
    ap.add_argument("--ghi-so-do", action="store_true")
    a = ap.parse_args()
    spark = (SparkSession.builder.appName(f"co_vetinh_chuyen_{a.nguon}")
             .config("spark.sql.session.timeZone", "UTC").getOrCreate())
    t0 = time.time()
    if a.nguon == "firms":
        ra = firms(spark)
    elif a.nguon == "weather":
        ra = open_meteo(spark, "thoi_tiet_0.5", f"{HDFS}/weather", a.phan_vung)
    else:
        ra = open_meteo(spark, "cams_1", f"{HDFS}/cams_co", a.phan_vung)
    giay = time.time() - t0
    df = spark.read.parquet(ra)
    so_dong = df.count()
    print(f"KET_QUA {a.nguon} dong={so_dong} giay={giay:.1f} cot={df.columns}")
    if a.nguon == "firms":
        df.groupBy("year", "nguon").count().orderBy("year", "nguon").show()
    if a.ghi_so_do:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        from ghi_so_do import ghi
        ghi("03", "chuyen_doi", "thoi_gian_chuyen", round(giay, 1), "s", phuong_an="B_spark", nhan=a.nguon)
        ghi("03", "chuyen_doi", "so_dong", so_dong, "dong", phuong_an="B_spark", nhan=a.nguon)
    spark.stop()


if __name__ == "__main__":
    main()
