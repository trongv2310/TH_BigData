"""
GĐ04: tạo bảng ô–ngày `o_ngay` từ s5p_co + firms + weather (+ bảng ô lưới), đúng ý slide 15:
gộp từng nguồn về chung lưới ô 0,1° và cùng ngày rồi mới ghép.

    bash pipeline/infra/spark_nop.sh pipeline/jobs/xu_ly_o_ngay.py [--qa 0.5] [--tong-hop] [--ghi-so-do tao_o_ngay --phuong-an ...]

Cột của o_ngay: ngay, o_lat, o_lon, co_tb, co_trung_vi, co_do_lech, so_diem_anh, co_hieu_chinh_tb, gio_u_tb, gio_v_tb,
so_diem_chay, tong_frp, so_diem_chay_tin_cay, so_diem_chay_3x3, frp_3x3, nhiet_do, do_am, ap_suat, may, toc_do_gio, huong_gio,
mua_ngay, ty_le_dat_vn, tinh, vung, vung_trong_tam, thang (phân vùng).
"""
import argparse
import sys
import time
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

HDFS = "hdfs://localhost:9000/co_vetinh"
GOC = Path(__file__).resolve().parents[2]
LAT0, LON0 = 8.2, 102.1


def gan_o(df, buoc, cot_lat="lat", cot_lon="lon"):
    return (df.withColumn("o_lat", F.floor((F.col(cot_lat) - LAT0) / buoc).cast("int"))
              .withColumn("o_lon", F.floor((F.col(cot_lon) - LON0) / buoc).cast("int")))


def tao_o_ngay(spark, qa, buoc):
    s5p = spark.read.parquet(f"{HDFS}/s5p_co")
    loc = s5p.where(F.col("qa") > qa)
    co_o = (gan_o(loc, buoc).withColumnRenamed("date", "ngay")
            .groupBy("ngay", "o_lat", "o_lon")
            .agg(F.avg("co").alias("co_tb"), F.percentile_approx("co", 0.5).alias("co_trung_vi"),
                 F.stddev("co").alias("co_do_lech"), F.count(F.lit(1)).alias("so_diem_anh"),
                 F.avg("co_hieu_chinh").alias("co_hieu_chinh_tb"), F.avg("gio_u").alias("gio_u_tb"),
                 F.avg("gio_v").alias("gio_v_tb")))

    firms = spark.read.parquet(f"{HDFS}/firms").where(
        (F.col("lat") >= LAT0) & (F.col("lat") <= 23.4) & (F.col("lon") >= LON0) & (F.col("lon") <= 109.5))
    chay = (gan_o(firms, buoc).groupBy(F.col("ngay_vn").alias("ngay"), "o_lat", "o_lon")
            .agg(F.count(F.lit(1)).alias("so_diem_chay"), F.sum("frp").alias("tong_frp"),
                 F.sum(F.col("do_tin_cay").isin("n", "h").cast("int")).alias("so_diem_chay_tin_cay")))
    lech = F.array(*[F.lit(d) for d in (-1, 0, 1)])
    chay_3x3 = (chay.withColumn("di", F.explode(lech)).withColumn("dj", F.explode(lech))
                .groupBy("ngay", (F.col("o_lat") + F.col("di")).alias("o_lat"), (F.col("o_lon") + F.col("dj")).alias("o_lon"))
                .agg(F.sum("so_diem_chay").alias("so_diem_chay_3x3"), F.sum("tong_frp").alias("frp_3x3")))

    tt = spark.read.parquet(f"{HDFS}/weather")
    he = round(0.5 / buoc)   # số ô CO trên một cạnh ô thời tiết (0,5° / 0,1° = 5)
    tt_gio = (tt.where(F.hour("thoi_gian_utc") == 6)   # 06:00 UTC = 13:00 giờ VN, vệ tinh qua ~13:30
              .select(F.to_date("thoi_gian_utc").alias("ngay"), F.col("o_lat").alias("w_lat"), F.col("o_lon").alias("w_lon"),
                      F.col("temperature_2m").alias("nhiet_do"), F.col("relative_humidity_2m").alias("do_am"),
                      F.col("surface_pressure").alias("ap_suat"), F.col("cloud_cover").alias("may"),
                      F.col("wind_speed_10m").alias("toc_do_gio"), F.col("wind_direction_10m").alias("huong_gio")))
    tt_mua = (tt.groupBy(F.to_date(F.from_utc_timestamp("thoi_gian_utc", "Asia/Ho_Chi_Minh")).alias("ngay"),
                         F.col("o_lat").alias("w_lat"), F.col("o_lon").alias("w_lon"))
              .agg(F.sum("precipitation").alias("mua_ngay")))
    thoi_tiet = tt_gio.join(tt_mua, ["ngay", "w_lat", "w_lon"], "left")

    o_luoi = (spark.read.option("header", True).option("inferSchema", True).csv(f"{HDFS}/raw/ranh_gioi/o_luoi_0.1.csv")
              .select("o_lat", "o_lon", "ty_le_dat_vn", "tinh", "vung", "vung_trong_tam"))

    o_ngay = (co_o.join(chay, ["ngay", "o_lat", "o_lon"], "left")
              .join(chay_3x3, ["ngay", "o_lat", "o_lon"], "left")
              .withColumn("w_lat", F.floor(F.col("o_lat") / he).cast("int"))
              .withColumn("w_lon", F.floor(F.col("o_lon") / he).cast("int"))
              .join(thoi_tiet, ["ngay", "w_lat", "w_lon"], "left").drop("w_lat", "w_lon")
              .join(F.broadcast(o_luoi), ["o_lat", "o_lon"], "left")
              .fillna(0, ["so_diem_chay", "tong_frp", "so_diem_chay_tin_cay", "so_diem_chay_3x3", "frp_3x3"])
              .withColumn("thang", F.date_format("ngay", "yyyy-MM")))
    return s5p, loc, firms, o_ngay


def tong_hop(spark, s5p, o_ngay, ra_local):
    """Bảng tổng hợp Spark SQL -> HDFS /output và CSV cục bộ data/ket_qua/ để vẽ."""
    o_ngay.createOrReplaceTempView("o_ngay")
    s5p.createOrReplaceTempView("s5p_co")
    bang = {
        "vung_thang": """
            SELECT thang, vung_trong_tam AS vung, COUNT(*) AS so_o_ngay, SUM(so_diem_anh) AS so_diem_anh,
                   AVG(co_tb) AS co_tb, PERCENTILE_APPROX(co_tb, 0.95) AS co_p95, SUM(so_diem_chay) AS so_diem_chay,
                   AVG(mua_ngay) AS mua_tb, AVG(toc_do_gio) AS gio_tb
            FROM o_ngay WHERE vung_trong_tam <> '' AND ty_le_dat_vn >= 0.5 GROUP BY thang, vung_trong_tam
            UNION ALL
            SELECT thang, 'Cả nước' AS vung, COUNT(*), SUM(so_diem_anh), AVG(co_tb), PERCENTILE_APPROX(co_tb, 0.95),
                   SUM(so_diem_chay), AVG(mua_ngay), AVG(toc_do_gio)
            FROM o_ngay WHERE ty_le_dat_vn >= 0.5 GROUP BY thang""",
        "vung6_thang": """
            SELECT thang, vung, COUNT(*) AS so_o_ngay, AVG(co_tb) AS co_tb, SUM(so_diem_chay) AS so_diem_chay
            FROM o_ngay WHERE vung <> '' AND ty_le_dat_vn >= 0.5 GROUP BY thang, vung""",
        "do_phu_ngay": """
            SELECT ngay, COUNT(*) AS so_o_co_du_lieu, SUM(CASE WHEN ty_le_dat_vn >= 0.5 THEN 1 ELSE 0 END) AS so_o_dat_vn,
                   AVG(so_diem_anh) AS diem_anh_tb_moi_o
            FROM o_ngay GROUP BY ngay""",
        "o_mua": """
            SELECT o_lat, o_lon,
                   CASE WHEN MONTH(ngay) BETWEEN 1 AND 4 THEN 'kho' WHEN MONTH(ngay) BETWEEN 6 AND 10 THEN 'mua' END AS mua,
                   AVG(co_tb) AS co_tb, COUNT(*) AS so_ngay, SUM(so_diem_chay) AS so_diem_chay
            FROM o_ngay WHERE MONTH(ngay) NOT IN (5, 11, 12) GROUP BY 1, 2, 3""",
        "ti_le_qa_thang": """
            SELECT DATE_FORMAT(date, 'yyyy-MM') AS thang, COUNT(*) AS so_diem_co_gia_tri,
                   SUM(CASE WHEN qa > 0.5 THEN 1 ELSE 0 END) AS so_qa_05, SUM(CASE WHEN qa > 0.7 THEN 1 ELSE 0 END) AS so_qa_07
            FROM s5p_co GROUP BY DATE_FORMAT(date, 'yyyy-MM')""",
    }
    ra_local.mkdir(parents=True, exist_ok=True)
    kq = {}
    for ten, sql in bang.items():
        df = spark.sql(sql)
        df.coalesce(1).write.mode("overwrite").parquet(f"{HDFS}/output/{ten}")
        pdf = df.toPandas().sort_values(df.columns[0])
        pdf.to_csv(ra_local / f"{ten}.csv", index=False, encoding="utf-8")
        kq[ten] = pdf
        print(f"  {ten}: {len(pdf)} dong -> {HDFS}/output/{ten}, {ra_local / (ten + '.csv')}", flush=True)
    return kq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--qa", type=float, default=0.5)
    ap.add_argument("--buoc", type=float, default=0.1)
    ap.add_argument("--ra", default=f"{HDFS}/o_ngay")
    ap.add_argument("--tong-hop", action="store_true", help="chay them Spark SQL tong hop, kiem tra bao toan, ghi CSV")
    ap.add_argument("--ghi-so-do", default="", help="ten thi nghiem de ghi thoi gian (giai doan 04)")
    ap.add_argument("--phuong-an", default="")
    a = ap.parse_args()
    spark = SparkSession.builder.appName("co_vetinh_o_ngay").getOrCreate()
    sys.path.insert(0, str(GOC / "pipeline" / "tools"))
    from ghi_so_do import ghi

    t0 = time.time()
    s5p, loc, firms, o_ngay = tao_o_ngay(spark, a.qa, a.buoc)
    o_ngay.write.mode("overwrite").partitionBy("thang").parquet(a.ra)
    giay = time.time() - t0
    cau_hinh = (f"master={spark.sparkContext.master}, shuffle.partitions={spark.conf.get('spark.sql.shuffle.partitions')}, "
                f"aqe={spark.conf.get('spark.sql.adaptive.enabled')}")
    print(f"KET_QUA tao o_ngay {giay:.1f}s ({cau_hinh})", flush=True)
    if a.ghi_so_do:
        ghi("04", a.ghi_so_do, "thoi_gian_job", round(giay, 2), "s", phuong_an=a.phuong_an, ghi_chu=cau_hinh)

    if a.tong_hop:
        on = spark.read.parquet(a.ra)
        n_vao, n_loc = s5p.count(), loc.count()
        n_on, tong_diem = on.count(), on.agg(F.sum("so_diem_anh")).first()[0]
        n_firms = firms.count()
        tong_chay = on.agg(F.sum("so_diem_chay")).first()[0]
        chay_co_o = (gan_o(firms, a.buoc).groupBy(F.col("ngay_vn").alias("ngay"), "o_lat", "o_lon").count()
                     .join(on.select("ngay", "o_lat", "o_lon"), ["ngay", "o_lat", "o_lon"], "inner")
                     .agg(F.sum("count")).first()[0] or 0)
        so_ngay = on.select("ngay").distinct().count()
        print(f"KIEM_TRA s5p_co={n_vao} qa>{a.qa}={n_loc} ({100 * n_loc / n_vao:.1f}%) o_ngay={n_on} ngay={so_ngay} "
              f"tong_so_diem_anh={tong_diem} (khop: {tong_diem == n_loc}) firms_trong_khung={n_firms} "
              f"chay_gan_vao_o_co_CO={tong_chay} (dem doc lap {chay_co_o}, khop: {tong_chay == chay_co_o})", flush=True)
        nhan = f"qa_{a.qa:g}".replace(".", "_")
        ghi("04", "tao_o_ngay", "so_dong_vao", n_vao, "dong", phuong_an=nhan, ghi_chu="s5p_co, moi diem anh co gia tri CO")
        ghi("04", "tao_o_ngay", "so_dong_sau_loc_qa", n_loc, "dong", phuong_an=nhan)
        ghi("04", "tao_o_ngay", "ti_le_giu_lai", round(100 * n_loc / n_vao, 2), "%", phuong_an=nhan)
        ghi("04", "tao_o_ngay", "so_dong_o_ngay", n_on, "dong", phuong_an=nhan)
        ghi("04", "tao_o_ngay", "so_ngay_co_du_lieu", so_ngay, "ngay", phuong_an=nhan)
        ghi("04", "tao_o_ngay", "diem_anh_tb_moi_o", round(tong_diem / n_on, 3), "diem anh", phuong_an=nhan)
        ghi("04", "tao_o_ngay", "so_o_co_du_lieu_tb_ngay", round(n_on / so_ngay, 1), "o", phuong_an=nhan)
        ghi("04", "tao_o_ngay", "firms_trong_khung", n_firms, "diem chay", phuong_an=nhan)
        ghi("04", "tao_o_ngay", "diem_chay_trung_o_co_CO", tong_chay, "diem chay", phuong_an=nhan,
            ghi_chu="diem chay roi vao o-ngay co du lieu CO (o-ngay khong co CO thi khong co dong)")
        if a.qa == 0.5:
            kq = tong_hop(spark, s5p, on, GOC / "data" / "ket_qua")
            for _, r in kq["ti_le_qa_thang"].iterrows():
                ghi("04", "ti_le_qa", "ti_le_qa_tren_0_5", round(100 * r["so_qa_05"] / r["so_diem_co_gia_tri"], 1), "%",
                    nhan=r["thang"])
            for _, r in kq["vung_thang"].iterrows():
                ghi("04", "co_vung_thang", "co_tb", round(float(r["co_tb"]), 5), "mol/m2", phuong_an=r["vung"], nhan=r["thang"])
    spark.stop()


if __name__ == "__main__":
    main()
