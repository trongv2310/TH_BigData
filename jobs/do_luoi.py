"""
GĐ04, thí nghiệm `do_phan_giai_luoi`: gộp điểm ảnh CO (qa > 0,5) của đủ 2 năm về lưới 0,05° / 0,1° / 0,25°,
đo số ô–ngày, số ô có dữ liệu trung bình mỗi ngày, số điểm ảnh trung bình mỗi ô, tỉ lệ ô chỉ có 1 điểm ảnh.
Xác nhận lại phép đo thử 14 ngày ở GĐ00 (QD-005).

    bash pipeline/infra/spark_nop.sh pipeline/jobs/do_luoi.py
"""
import sys
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from ghi_so_do import ghi  # noqa: E402

spark = SparkSession.builder.appName("co_vetinh_do_luoi").getOrCreate()
diem = spark.read.parquet("hdfs://localhost:9000/co_vetinh/s5p_co").where("qa > 0.5").select("date", "lat", "lon").cache()
so_ngay = diem.select("date").distinct().count()
for buoc in (0.05, 0.1, 0.25):
    o = (diem.groupBy("date", F.floor((F.col("lat") - 8.2) / buoc).alias("i"), F.floor((F.col("lon") - 102.1) / buoc).alias("j"))
         .count())
    r = o.agg(F.count(F.lit(1)).alias("o_ngay"), F.avg("count").alias("diem_tb"),
              F.avg((F.col("count") == 1).cast("int")).alias("mot_diem")).first()
    pa = f"luoi_{buoc:g}".replace(".", "_")
    print(f"KET_QUA {pa}: o_ngay={r['o_ngay']:,} o/ngay={r['o_ngay'] / so_ngay:,.0f} diem/o={r['diem_tb']:.2f} "
          f"o_1_diem={100 * r['mot_diem']:.1f}%", flush=True)
    ghi("04", "do_phan_giai_luoi", "so_o_ngay", r["o_ngay"], "o-ngay", phuong_an=pa, nhan="2024-2025")
    ghi("04", "do_phan_giai_luoi", "so_o_co_du_lieu_tb_ngay", round(r["o_ngay"] / so_ngay), "o", phuong_an=pa, nhan="2024-2025")
    ghi("04", "do_phan_giai_luoi", "diem_anh_tb_moi_o", round(r["diem_tb"], 2), "diem anh", phuong_an=pa, nhan="2024-2025")
    ghi("04", "do_phan_giai_luoi", "ti_le_o_chi_1_diem", round(100 * r["mot_diem"], 1), "%", phuong_an=pa, nhan="2024-2025")
spark.stop()
