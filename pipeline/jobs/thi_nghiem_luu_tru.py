"""
GĐ03: thí nghiệm lưu trữ trên bảng s5p_co.

  --loai dinh_dang : dữ liệu năm 2025 ghi thành CSV, CSV gzip, Parquet (snappy/gzip/zstd), ORC (snappy/zstd);
                     đo dung lượng HDFS, thời gian ghi, 3 truy vấn × 3 lần; đo xong xoá từng biến thể.
  --loai phan_vung : toàn bộ 2 năm, phân vùng theo ngày / theo tháng / không phân vùng (sắp theo ngày); số file, thời gian quét và lọc.
  --loai nhan_ban  : ghi cùng bảng với dfs.replication 1/2/3; dung lượng thật trên đĩa; tắt 1 DataNode xem còn đọc được không.

Truy vấn:
  Q1 đếm dòng + CO trung bình toàn bảng (đọc 1 cột)
  Q2 CO trung bình theo tháng, chỉ điểm qa > 0,5 (đọc 3 cột)
  Q3 tháng 3/2025, vùng Tây Bắc (lat 20,5–23,4; lon 102,1–105,5), qa > 0,5 (lọc theo ngày + toạ độ)

    spark-submit --master yarn ... pipeline/jobs/thi_nghiem_luu_tru.py --loai dinh_dang
"""
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from ghi_so_do import ghi  # noqa: E402

HDFS = "hdfs://localhost:9000/co_vetinh"
TN = f"{HDFS}/thi_nghiem"
LAP = 3


def hdfs(*args):
    return subprocess.run(["hdfs", "dfs", *args], capture_output=True, text=True).stdout


def du_mb(path):
    """(MB dữ liệu, MB thật trên đĩa tính cả bản sao) theo `hdfs dfs -du -s`."""
    cot = hdfs("-du", "-s", path.replace("hdfs://localhost:9000", "")).split()
    return int(cot[0]) / 2**20, int(cot[1]) / 2**20


def so_file(path):
    cot = hdfs("-count", path.replace("hdfs://localhost:9000", "")).split()   # DIR_COUNT FILE_COUNT CONTENT_SIZE PATH
    return int(cot[0]), int(cot[1])


def xoa(path):
    hdfs("-rm", "-r", "-f", "-skipTrash", path.replace("hdfs://localhost:9000", ""))


def giu_dia(toi_thieu=5.5):
    con = shutil.disk_usage("/mnt/f").free / 2**30
    if con < toi_thieu:
        raise SystemExit(f"!! O F: chi con {con:.1f} GB, dung thi nghiem de giu >= 5 GB")
    return con


def bam(fn):
    t0 = time.time()
    kq = fn()
    return time.time() - t0, kq


def truy_van(df, nam):
    tay_bac = ((F.col("lat") >= 20.5) & (F.col("lon") <= 105.5))
    return {
        "q1": lambda: df.agg(F.count(F.lit(1)), F.avg("co")).collect(),
        "q2": lambda: df.where("qa > 0.5").groupBy(F.date_format("date", "yyyy-MM")).agg(F.avg("co")).collect(),
        "q3": lambda: df.where((F.col("date") >= f"{nam}-03-01") & (F.col("date") <= f"{nam}-03-31") & tay_bac & (F.col("qa") > 0.5))
                        .agg(F.count(F.lit(1)), F.avg("co")).collect(),
    }


def dinh_dang(spark, schema, bang, nam):
    goc = spark.read.parquet(bang).where(f"date >= '{nam}-01-01' AND date <= '{nam}-12-31'")
    bang_nam = goc.coalesce(8).cache()
    n = bang_nam.count()
    print(f"Du lieu {nam}: {n:,} dong")
    phuong_an = [("csv", "csv", None), ("csv_gzip", "csv", "gzip"), ("parquet_snappy", "parquet", "snappy"),
                 ("parquet_gzip", "parquet", "gzip"), ("parquet_zstd", "parquet", "zstd"),
                 ("orc_snappy", "orc", "snappy"), ("orc_zstd", "orc", "zstd")]
    for ten, fmt, nen in phuong_an:
        giu_dia()
        ra = f"{TN}/dinh_dang/{ten}"
        w = bang_nam.write.mode("overwrite").format(fmt)
        if fmt == "csv":
            w = w.option("header", True)
        if nen:
            w = w.option("compression", nen)
        giay_ghi, _ = bam(lambda: w.save(ra))
        mb, _ = du_mb(ra)
        r = spark.read.format(fmt)
        if fmt == "csv":
            r = r.option("header", True).schema(schema)
        df = r.load(ra)
        ghi("03", "dinh_dang", "dung_luong", round(mb, 2), "MB", phuong_an=ten, nhan=nam, ghi_chu=f"{n} dong, 8 file")
        ghi("03", "dinh_dang", "byte_moi_dong", round(mb * 2**20 / n, 2), "B/dong", phuong_an=ten, nhan=nam)
        ghi("03", "dinh_dang", "thoi_gian_ghi", round(giay_ghi, 2), "s", phuong_an=ten, nhan=nam)
        dong = [f"{ten:<15} {mb:8.1f} MB  ghi {giay_ghi:5.1f}s"]
        for q, fn in truy_van(df, nam).items():
            fn()  # chạy nóng 1 lần, không tính
            for _ in range(LAP):
                giay, _ = bam(fn)
                ghi("03", "dinh_dang", f"thoi_gian_{q}", round(giay, 3), "s", phuong_an=ten, nhan=nam)
            dong.append(f"{q} {giay:5.2f}s")
        print("  ".join(dong), flush=True)
        xoa(ra)
    bang_nam.unpersist()


def phan_vung(spark):
    goc = spark.read.parquet(f"{HDFS}/s5p_co")
    n = goc.count()
    cach = {
        "theo_ngay": lambda p: goc.repartition("date").write.mode("overwrite").partitionBy("date").parquet(p),
        "theo_thang": lambda p: (goc.withColumn("thang", F.date_format("date", "yyyy-MM")).repartition("thang")
                                 .write.mode("overwrite").partitionBy("thang").parquet(p)),
        "khong_phan_vung": lambda p: goc.repartition(8).sortWithinPartitions("date").write.mode("overwrite").parquet(p),
    }
    for ten, ghi_bang in cach.items():
        giu_dia()
        ra = f"{TN}/phan_vung/{ten}"
        giay_ghi, _ = bam(lambda: ghi_bang(ra))
        thu_muc, tep = so_file(ra)
        mb, _ = du_mb(ra)
        df = spark.read.parquet(ra)
        qs = {
            "quet_toan_bo": lambda: df.agg(F.count(F.lit(1)), F.avg("co")).collect(),
            "loc_1_ngay": lambda: (df.where("thang = '2025-03'") if "thang" in df.columns else df)
                                   .where("date = '2025-03-15'").agg(F.count(F.lit(1)), F.avg("co")).collect(),
            "loc_1_thang": lambda: (df.where("thang = '2025-03'") if "thang" in df.columns else
                                    df.where("date >= '2025-03-01' AND date <= '2025-03-31'"))
                                   .agg(F.count(F.lit(1)), F.avg("co")).collect(),
        }
        ghi("03", "phan_vung", "so_file", tep, "file", phuong_an=ten, ghi_chu=f"{thu_muc} thu muc, {n} dong, {mb:.0f} MB")
        ghi("03", "phan_vung", "thoi_gian_ghi", round(giay_ghi, 2), "s", phuong_an=ten)
        dong = [f"{ten:<16} {tep:4d} file {mb:7.1f} MB ghi {giay_ghi:5.1f}s"]
        for q, fn in qs.items():
            fn()
            for _ in range(LAP):
                giay, _ = bam(fn)
                ghi("03", "phan_vung", f"thoi_gian_{q}", round(giay, 3), "s", phuong_an=ten)
            dong.append(f"{q} {giay:5.2f}s")
        print("  ".join(dong), flush=True)
        xoa(ra)


def nhan_ban(spark, bang, nam):
    """Ghi bảng 1 lần bằng Spark (replication 1), rồi `hdfs dfs -D dfs.replication=r -cp` ra bản r1/r2/r3.
    (Đặt dfs.replication trong cấu hình Hadoop của Spark lúc đang chạy không có tác dụng: đã thử, 3 bản đều chiếm như nhau.)"""
    goc = spark.read.parquet(bang).where(f"date >= '{nam}-01-01' AND date <= '{nam}-12-31'").coalesce(8)
    nguon = f"{TN}/nhan_ban/nguon"
    goc.write.mode("overwrite").parquet(nguon)
    for r in (1, 2, 3):
        giu_dia()
        ra = f"{TN}/nhan_ban/r{r}"
        xoa(ra)
        t0 = time.time()
        subprocess.run(["hdfs", "dfs", "-D", f"dfs.replication={r}", "-cp", nguon.replace("hdfs://localhost:9000", ""),
                        ra.replace("hdfs://localhost:9000", "")], check=True, capture_output=True)
        giay = time.time() - t0
        mb, mb_dia = du_mb(ra)
        ghi("03", "nhan_ban", "dung_luong_that", round(mb_dia, 2), "MB", phuong_an=f"r{r}", ghi_chu=f"du lieu {mb:.1f} MB")
        ghi("03", "nhan_ban", "thoi_gian_chep", round(giay, 2), "s", phuong_an=f"r{r}", ghi_chu="hdfs dfs -cp, gom khoi dong JVM")
        print(f"replication {r}: {mb:.1f} MB du lieu, {mb_dia:.1f} MB tren dia, chep {giay:.1f}s", flush=True)
    xoa(nguon)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--loai", choices=["dinh_dang", "phan_vung", "nhan_ban"], required=True)
    ap.add_argument("--bang", default=f"{HDFS}/s5p_co")
    ap.add_argument("--nam", default="2025")
    a = ap.parse_args()
    spark = (SparkSession.builder.appName(f"co_vetinh_thi_nghiem_{a.loai}")
             .config("spark.sql.session.timeZone", "UTC").getOrCreate())
    schema = spark.read.parquet(a.bang).schema
    {"dinh_dang": lambda: dinh_dang(spark, schema, a.bang, a.nam), "phan_vung": lambda: phan_vung(spark),
     "nhan_ban": lambda: nhan_ban(spark, a.bang, a.nam)}[a.loai]()
    spark.stop()


if __name__ == "__main__":
    main()
