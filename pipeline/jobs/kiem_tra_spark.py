"""
Job kiểm tra môi trường (GĐ01): tính số pi bằng Monte Carlo trên nhiều partition, ghi/đọc một bảng nhỏ trên HDFS.
    spark-submit [--master yarn ...] pipeline/jobs/kiem_tra_spark.py [--giu 30]
--giu N: giữ ứng dụng thêm N giây sau khi xong để đo RAM driver/executor từ ngoài.
"""
import argparse
import random
import time

from pyspark.sql import SparkSession

ap = argparse.ArgumentParser()
ap.add_argument("--mau", type=int, default=4_000_000)
ap.add_argument("--partition", type=int, default=8)
ap.add_argument("--giu", type=int, default=0)
a = ap.parse_args()

spark = SparkSession.builder.appName("co_vetinh_kiem_tra").getOrCreate()
sc = spark.sparkContext


def trong_hinh_tron(_):
    x, y = random.random(), random.random()
    return 1 if x * x + y * y <= 1 else 0


n_trong = sc.parallelize(range(a.mau), a.partition).map(trong_hinh_tron).sum()
print(f"PI ~ {4 * n_trong / a.mau:.5f}  (master={sc.master}, app={sc.applicationId}, executor={sc._jsc.sc().getExecutorMemoryStatus().size() - 1})")

duong_dan = "hdfs://localhost:9000/co_vetinh/thu_nghiem_moi_truong/bang_nho"
spark.range(0, 100_000).selectExpr("id", "id % 7 as nhom").write.mode("overwrite").parquet(duong_dan)
print("Doc lai tu HDFS:", spark.read.parquet(duong_dan).count(), "dong")
if a.giu:
    time.sleep(a.giu)
spark.stop()
