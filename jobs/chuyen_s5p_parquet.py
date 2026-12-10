"""
GĐ03: chuyển file NetCDF Sentinel-5P CO trên HDFS thành bảng Parquet `s5p_co` phân vùng theo ngày.

Spark đọc file .nc dạng nhị phân (nguồn `binaryFile`), mỗi task mở file trong bộ nhớ bằng h5py và trả về pandas DataFrame
(mapInPandas, truyền qua Arrow). Giữ mọi điểm ảnh trong khung VN có giá trị CO, kèm cột qa (QD-004).

    spark-submit --master yarn ... pipeline/jobs/chuyen_s5p_parquet.py \
        --vao 'hdfs:///co_vetinh/raw/s5p/*/*.nc' --ra hdfs:///co_vetinh/s5p_co [--nen snappy] [--ghi-so-do chuyen_doi]
"""
import argparse
import io
import re
import sys
import time
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import types as T

VN = dict(lon_min=102.1, lat_min=8.2, lon_max=109.5, lat_max=23.4)
SCHEMA = T.StructType([
    T.StructField("thoi_gian_utc", T.TimestampType()), T.StructField("quy_dao", T.IntegerType()),
    T.StructField("lat", T.FloatType()), T.StructField("lon", T.FloatType()),
    T.StructField("co", T.FloatType()), T.StructField("co_hieu_chinh", T.FloatType()),
    T.StructField("co_sai_so", T.FloatType()), T.StructField("qa", T.FloatType()),
    T.StructField("gio_u", T.FloatType()), T.StructField("gio_v", T.FloatType()),
    T.StructField("date", T.DateType()),
])


def doc_mot_file(ten, noi_dung):
    """bytes của một file .nc -> pandas DataFrame theo SCHEMA (chỉ điểm trong khung VN có giá trị CO)."""
    import h5py
    import numpy as np
    import pandas as pd
    with h5py.File(io.BytesIO(noi_dung), "r") as h:
        p = h["PRODUCT"]
        co = p["carbonmonoxide_total_column"][0]
        lat, lon = p["latitude"][0], p["longitude"][0]
        he_so = float(np.ravel(p["qa_value"].attrs.get("scale_factor", 1.0))[0])
        qa = p["qa_value"][0].astype("f4") * np.float32(he_so)
        t = np.array([s.decode()[:23] for s in p["time_utc"][0]], dtype="datetime64[ms]")
        cot = {k: p[v][0] for k, v in (("co_hieu_chinh", "carbonmonoxide_total_column_corrected"),
                                         ("co_sai_so", "carbonmonoxide_total_column_precision"),
                                         ("gio_u", "SUPPORT_DATA/INPUT_DATA/eastward_wind"),
                                         ("gio_v", "SUPPORT_DATA/INPUT_DATA/northward_wind"))}
    ok = ((lat >= VN["lat_min"]) & (lat <= VN["lat_max"]) & (lon >= VN["lon_min"]) & (lon <= VN["lon_max"])
          & np.isfinite(co) & (co < 9e36))
    tg = np.broadcast_to(t[:, None], co.shape)[ok]
    m = re.search(r"_(\d{5})_\d{2}_\d{6}_", ten)
    df = pd.DataFrame({
        "thoi_gian_utc": pd.to_datetime(tg), "quy_dao": np.int32(int(m.group(1)) if m else -1),
        "lat": lat[ok].astype("f4"), "lon": lon[ok].astype("f4"), "co": co[ok].astype("f4"),
        **{k: np.where(v[ok] < 9e36, v[ok], np.nan).astype("f4") for k, v in cot.items()},
        "qa": qa[ok],
    })
    df["date"] = df["thoi_gian_utc"].dt.date
    return df[[f.name for f in SCHEMA.fields]]


def chuyen(lo):
    import pandas as pd
    for pdf in lo:
        ra = [doc_mot_file(p.rsplit("/", 1)[-1], bytes(c)) for p, c in zip(pdf["path"], pdf["content"])]
        if ra:
            yield pd.concat(ra, ignore_index=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", default="hdfs:///co_vetinh/raw/s5p/*/*.nc")
    ap.add_argument("--ra", default="hdfs:///co_vetinh/s5p_co")
    ap.add_argument("--nen", default="snappy")
    ap.add_argument("--ghi-so-do", default="", help="ten thi nghiem de ghi so do (giai doan 03); bo trong = khong ghi")
    ap.add_argument("--phuong-an", default="B_spark")
    ap.add_argument("--nhan", default="")
    a = ap.parse_args()

    spark = (SparkSession.builder.appName("co_vetinh_chuyen_s5p")
             .config("spark.sql.session.timeZone", "UTC")
             .config("spark.sql.execution.arrow.maxRecordsPerBatch", "16")   # mỗi lô 16 file .nc (~8 MB) cho mỗi lần gọi pandas
             .getOrCreate())
    t0 = time.time()
    tho = spark.read.format("binaryFile").load(a.vao)
    so_file = tho.count()
    bang = tho.select("path", "content").mapInPandas(chuyen, SCHEMA)
    (bang.repartition("date").write.mode("overwrite").partitionBy("date")
         .option("compression", a.nen).parquet(a.ra))
    giay = time.time() - t0
    doc_lai = spark.read.parquet(a.ra)
    so_dong, so_ngay = doc_lai.count(), doc_lai.select("date").distinct().count()
    print(f"KET_QUA file={so_file} dong={so_dong} ngay={so_ngay} giay={giay:.1f}")
    if a.ghi_so_do:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        from ghi_so_do import ghi
        ghi("03", a.ghi_so_do, "thoi_gian_chuyen", round(giay, 1), "s", phuong_an=a.phuong_an, nhan=a.nhan,
            ghi_chu=f"{so_file} file .nc -> Parquet {a.nen}, master {spark.sparkContext.master}")
        ghi("03", a.ghi_so_do, "so_dong", so_dong, "dong", phuong_an=a.phuong_an, nhan=a.nhan)
        ghi("03", a.ghi_so_do, "so_file_vao", so_file, "file", phuong_an=a.phuong_an, nhan=a.nhan)
        ghi("03", a.ghi_so_do, "so_ngay", so_ngay, "ngay", phuong_an=a.phuong_an, nhan=a.nhan)
    spark.stop()


if __name__ == "__main__":
    main()
