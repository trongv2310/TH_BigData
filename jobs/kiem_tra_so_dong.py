"""
Đếm lại số dòng các bảng chính trên HDFS và so với lần chạy chuẩn (11/12/2026, GĐ03–GĐ05).
Ghi metrics: giai đoạn 06, thí nghiệm kiem_tra_so_dong, chi_so so_dong (nhãn = bảng) và khop (1 = trùng).

    bash pipeline/infra/spark_nop.sh pipeline/jobs/kiem_tra_so_dong.py
"""
import sys
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from ghi_so_do import ghi  # noqa: E402

HDFS = "hdfs://localhost:9000/co_vetinh"
CHUAN = {   # số dòng lần chạy trước (nhật ký 03, 04, 05)
    "s5p_co": 7_987_247, "s5p_co qa>0,5": 6_518_835, "firms": 241_457, "weather": 2_403_528, "cams_co": 736_848,
    "o_ngay": 3_297_596, "o_ngay tong so_diem_anh": 6_518_835, "output/nguong_p95": 134_973,
}

spark = SparkSession.builder.appName("co_vetinh_kiem_tra_so_dong").getOrCreate()
s5p = spark.read.parquet(f"{HDFS}/s5p_co")
on = spark.read.parquet(f"{HDFS}/o_ngay")
dem = {
    "s5p_co": s5p.count(), "s5p_co qa>0,5": s5p.where("qa > 0.5").count(),
    "firms": spark.read.parquet(f"{HDFS}/firms").count(), "weather": spark.read.parquet(f"{HDFS}/weather").count(),
    "cams_co": spark.read.parquet(f"{HDFS}/cams_co").count(), "o_ngay": on.count(),
    "o_ngay tong so_diem_anh": on.agg(F.sum("so_diem_anh")).first()[0],
    "output/nguong_p95": spark.read.parquet(f"{HDFS}/output/nguong_p95").count(),
}
khop_het = True
for ten, n in dem.items():
    khop = int(n == CHUAN[ten])
    khop_het &= bool(khop)
    print(f"  {ten:<26} {n:>12,}  chuan {CHUAN[ten]:>12,}  {'KHOP' if khop else 'LECH ' + format(n - CHUAN[ten], '+,')}", flush=True)
    ghi("06", "kiem_tra_so_dong", "so_dong", n, "dong", nhan=ten, ghi_chu=f"chuan {CHUAN[ten]}")
    ghi("06", "kiem_tra_so_dong", "khop", khop, "1=khop", nhan=ten)
print(f"KIEM_TRA {'KHOP HET' if khop_het else 'CO LECH'} {sum(dem.values()):,} dong da dem", flush=True)
spark.stop()
