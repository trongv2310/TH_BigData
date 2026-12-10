"""
GĐ05: phân tích và học máy trên bảng o_ngay (+ firms đầy đủ).

  tuong_quan : tương quan Pearson giữa độ lệch CO (so với trung bình cùng ô cùng tháng) và log(1 + điểm cháy 3×3 ô),
               cùng ngày / trễ 1 / trễ 2 ngày; theo vùng × mùa
  kmeans     : phân cụm ô theo hồ sơ CO 12 tháng + mật độ điểm cháy; k = 2..8 theo silhouette; Bisecting K-Means đối chứng
  hoi_quy    : ước lượng CO ô–ngày 2025 (train 2024): khí hậu ô–tháng, Linear Regression, GBT
  nguong     : ngưỡng P95 ô–tháng (dưới 10 quan sát thì dùng P95 vùng–tháng) cho cảnh báo GĐ06; kiểm tra với điểm cháy

    bash pipeline/infra/spark_nop.sh pipeline/jobs/phan_tich_05.py [--phan tuong_quan kmeans hoi_quy nguong]
Ra: HDFS /co_vetinh/output/gd05/<bang>, CSV data/ket_qua/gd05/<bang>.csv, số đo metrics (giai đoạn 05).
"""
import argparse
import math
import sys
import time
from pathlib import Path

from pyspark.ml import Pipeline
from pyspark.ml.clustering import BisectingKMeans, KMeans
from pyspark.ml.evaluation import ClusteringEvaluator, RegressionEvaluator
from pyspark.ml.feature import StandardScaler, VectorAssembler
from pyspark.ml.regression import GBTRegressor, LinearRegression
from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC / "pipeline" / "tools"))
from ghi_so_do import ghi  # noqa: E402

HDFS = "hdfs://localhost:9000/co_vetinh"
RA_HDFS = f"{HDFS}/output/gd05"
RA_LOCAL = GOC / "data" / "ket_qua" / "gd05"
def cot_mua():   # tạo Column sau khi đã có SparkSession
    return F.when(F.month("ngay").between(1, 4), "kho").when(F.month("ngay").between(6, 10), "mua").otherwise("chuyen")


def luu(df, ten, csv=True):
    df.coalesce(1).write.mode("overwrite").parquet(f"{RA_HDFS}/{ten}")
    if csv:
        RA_LOCAL.mkdir(parents=True, exist_ok=True)
        pdf = spark.read.parquet(f"{RA_HDFS}/{ten}").toPandas()
        pdf.to_csv(RA_LOCAL / f"{ten}.csv", index=False, encoding="utf-8")
        return pdf


def chay_o_ngay():
    """Số điểm cháy theo ô–ngày (giờ VN) từ toàn bộ FIRMS, và tổng 3×3 ô quanh."""
    f = (spark.read.parquet(f"{HDFS}/firms")
         .where("lat >= 8.2 AND lat <= 23.4 AND lon >= 102.1 AND lon <= 109.5")
         .select(F.col("ngay_vn").alias("ngay"), F.floor((F.col("lat") - 8.2) / 0.1).cast("int").alias("o_lat"),
                 F.floor((F.col("lon") - 102.1) / 0.1).cast("int").alias("o_lon"), "frp"))
    o = f.groupBy("ngay", "o_lat", "o_lon").agg(F.count(F.lit(1)).alias("chay"), F.sum("frp").alias("frp"))
    lech = F.array(*[F.lit(d) for d in (-1, 0, 1)])
    o3 = (o.withColumn("di", F.explode(lech)).withColumn("dj", F.explode(lech))
          .groupBy("ngay", (F.col("o_lat") + F.col("di")).alias("o_lat"), (F.col("o_lon") + F.col("dj")).alias("o_lon"))
          .agg(F.sum("chay").alias("chay3"), F.sum("frp").alias("frp3")))
    return o, o3


def them_chay_tre(df, o, o3, tre=(0, 1, 2)):
    """Gắn số điểm cháy cùng ô (trễ 0) và 3×3 ô trễ 0/1/2 ngày (cháy xảy ra k ngày TRƯỚC ngày đo CO)."""
    df = df.join(o.select("ngay", "o_lat", "o_lon", F.col("chay").alias("chay_o"), F.col("frp").alias("frp_o")),
                 ["ngay", "o_lat", "o_lon"], "left")
    for k in tre:
        dk = o3.select(F.date_add("ngay", k).alias("ngay"), "o_lat", "o_lon",
                       F.col("chay3").alias(f"chay3_t{k}"), F.col("frp3").alias(f"frp3_t{k}"))
        df = df.join(dk, ["ngay", "o_lat", "o_lon"], "left")
    return df.fillna(0, ["chay_o", "frp_o"] + [f"{c}_t{k}" for k in tre for c in ("chay3", "frp3")])


def tuong_quan(on, o, o3):
    t0 = time.time()
    w = Window.partitionBy("o_lat", "o_lon", F.month("ngay"))
    d = (them_chay_tre(on.where("ty_le_dat_vn >= 0.5"), o, o3)
         .withColumn("lech", F.col("co_tb") - F.avg("co_tb").over(w)).withColumn("mua", cot_mua()))
    for k in (0, 1, 2):
        d = d.withColumn(f"x{k}", F.log1p(f"chay3_t{k}"))
    d = d.cache()
    nhom = [("Cả nước", F.lit(True))] + [(v, F.col("vung_trong_tam") == v) for v in ("Tây Bắc", "Hà Nội", "TP.HCM", "ĐBSCL")]
    dong = []
    for ten, dk in nhom:
        for mua in ("ca_nam", "kho", "mua"):
            dd = d.where(dk) if mua == "ca_nam" else d.where(dk & (F.col("mua") == mua))
            r = dd.agg(F.count(F.lit(1)).alias("n"), F.avg((F.col("chay3_t0") > 0).cast("int")).alias("ti_le_co_chay"),
                       *[F.corr("lech", f"x{k}").alias(f"r{k}") for k in (0, 1, 2)],
                       F.avg(F.when(F.col("chay3_t0") > 0, F.col("co_tb"))).alias("co_khi_co_chay"),
                       F.avg(F.when(F.col("chay3_t0") == 0, F.col("co_tb"))).alias("co_khi_khong_chay")).first()
            for k in (0, 1, 2):
                rk = r[f"r{k}"]
                dong.append((ten, mua, k, None if rk is None or math.isnan(rk) else float(rk), int(r["n"]),
                             float(r["ti_le_co_chay"] or 0), r["co_khi_co_chay"], r["co_khi_khong_chay"]))
                if rk is not None and not math.isnan(rk):
                    ghi("05", "tuong_quan", "r_pearson", round(rk, 4), "", phuong_an=f"tre_{k}_ngay", nhan=f"{ten}|{mua}",
                        ghi_chu=f"n={r['n']}; lech CO so voi TB o-thang vs log(1+diem chay 3x3)")
    bang = spark.createDataFrame(dong, "vung string, mua string, tre_ngay int, r double, n long, ti_le_co_chay double, "
                                       "co_khi_co_chay double, co_khi_khong_chay double")
    pdf = luu(bang, "tuong_quan")
    d.unpersist()
    ghi("05", "tuong_quan", "thoi_gian", round(time.time() - t0, 1), "s")
    print(pdf.round(4).to_string(index=False), flush=True)


def kmeans(on, o):
    t0 = time.time()
    hs =(on.where("ty_le_dat_vn > 0").withColumn("tn", F.month("ngay"))
          .groupBy("o_lat", "o_lon").pivot("tn", list(range(1, 13))).agg(F.avg("co_tb")))
    hs = hs.toDF("o_lat", "o_lon", *[f"co_t{m:02d}" for m in range(1, 13)]).dropna()
    chay_nam = o.groupBy("o_lat", "o_lon").agg((F.sum("chay") / 2.0).alias("chay_moi_nam"))
    hs = (hs.join(chay_nam, ["o_lat", "o_lon"], "left").fillna(0, ["chay_moi_nam"])
          .withColumn("log_chay", F.log1p("chay_moi_nam")))
    dac_trung = [f"co_t{m:02d}" for m in range(1, 13)] + ["log_chay"]
    prep = Pipeline(stages=[VectorAssembler(inputCols=dac_trung, outputCol="v"),
                            StandardScaler(inputCol="v", outputCol="features", withMean=True, withStd=True)]).fit(hs)
    x = prep.transform(hs).cache()
    n_o = x.count()
    ev = ClusteringEvaluator()
    tot = (None, -2)
    for k in range(2, 9):
        t1 = time.time()
        m = KMeans(k=k, seed=7).fit(x)
        s = ev.evaluate(m.transform(x))
        ghi("05", "kmeans", "silhouette", round(s, 4), "", phuong_an="kmeans", nhan=f"k={k}", ghi_chu=f"{n_o} o")
        ghi("05", "kmeans", "thoi_gian_huan_luyen", round(time.time() - t1, 2), "s", phuong_an="kmeans", nhan=f"k={k}")
        print(f"k={k} silhouette={s:.4f}", flush=True)
        if s > tot[1]:
            tot = (k, s, m)
    k, s, m = tot
    t1 = time.time()
    mb = BisectingKMeans(k=k, seed=7).fit(x)
    sb = ev.evaluate(mb.transform(x))
    ghi("05", "kmeans", "silhouette", round(sb, 4), "", phuong_an="bisecting", nhan=f"k={k}", ghi_chu="doi chung o k tot nhat")
    ghi("05", "kmeans", "thoi_gian_huan_luyen", round(time.time() - t1, 2), "s", phuong_an="bisecting", nhan=f"k={k}")
    print(f"Chon k={k} (silhouette {s:.4f}); Bisecting k={k}: {sb:.4f}", flush=True)
    nhan = m.transform(x).select("o_lat", "o_lon", F.col("prediction").alias("cum"), *dac_trung, "chay_moi_nam")
    # đánh số cụm theo CO trung bình tăng dần cho dễ đọc
    thu_tu = (nhan.groupBy("cum").agg(F.avg(sum(F.col(c) for c in dac_trung[:12]) / 12).alias("co_tb"))
              .withColumn("cum_moi", F.row_number().over(Window.orderBy("co_tb")) - 1))
    nhan = nhan.join(thu_tu.select("cum", "cum_moi"), "cum").drop("cum").withColumnRenamed("cum_moi", "cum")
    luu(nhan, "cum_o")
    tom = (nhan.groupBy("cum").agg(F.count(F.lit(1)).alias("so_o"), F.avg("chay_moi_nam").alias("chay_moi_nam_tb"),
                                   *[F.avg(c).alias(c) for c in dac_trung[:12]]).orderBy("cum"))
    pdf = luu(tom, "cum_tom_tat")
    ghi("05", "kmeans", "k_chon", k, "cum")
    ghi("05", "kmeans", "so_o", n_o, "o", ghi_chu="o cham dat lien VN co du 12 thang du lieu")
    ghi("05", "kmeans", "thoi_gian", round(time.time() - t0, 1), "s")
    x.unpersist()
    print(pdf.round(4).to_string(index=False), flush=True)


def hoi_quy(on, o, o3, ti_le_mau):
    t0 = time.time()
    d = them_chay_tre(on.where("ty_le_dat_vn > 0"), o, o3).withColumn("tn", F.month("ngay"))
    clim = (d.where(F.year("ngay") == 2024).groupBy("o_lat", "o_lon", "tn").agg(F.avg("co_tb").alias("clim")))
    d = (d.join(clim, ["o_lat", "o_lon", "tn"], "inner")
         .withColumn("sin_t", F.sin(2 * math.pi * F.col("tn") / 12)).withColumn("cos_t", F.cos(2 * math.pi * F.col("tn") / 12))
         .withColumn("lat_tam", 8.2 + (F.col("o_lat") + 0.5) * 0.1).withColumn("lon_tam", 102.1 + (F.col("o_lon") + 0.5) * 0.1))
    for c in ("chay_o", "chay3_t0", "chay3_t1", "chay3_t2"):
        d = d.withColumn(f"log_{c}", F.log1p(c))
    dac_trung = ["clim", "log_chay_o", "log_chay3_t0", "log_chay3_t1", "log_chay3_t2", "frp3_t0", "gio_u_tb", "gio_v_tb",
                 "nhiet_do", "do_am", "ap_suat", "may", "toc_do_gio", "mua_ngay", "sin_t", "cos_t", "lat_tam", "lon_tam"]
    d = d.dropna(subset=dac_trung + ["co_tb"])
    train = d.where(F.year("ngay") == 2024).sample(fraction=ti_le_mau, seed=7).cache()
    test = d.where(F.year("ngay") == 2025).cache()
    n_train, n_test = train.count(), test.count()
    print(f"train {n_train:,} dong (mau {ti_le_mau:.0%} cua 2024), test {n_test:,} dong (2025)", flush=True)
    va = VectorAssembler(inputCols=dac_trung, outputCol="features")
    ev = {m: RegressionEvaluator(labelCol="co_tb", predictionCol="pred", metricName=m) for m in ("rmse", "mae", "r2")}
    kq = {}

    def danh_gia(ten, du_doan, giay):
        kq[ten] = {m: ev[m].evaluate(du_doan) for m in ev}
        kq[ten]["giay"] = giay
        for m, v in kq[ten].items():
            ghi("05", "hoi_quy", m if m != "giay" else "thoi_gian_huan_luyen", round(v, 6 if m != "giay" else 1),
                {"rmse": "mol/m2", "mae": "mol/m2", "r2": "", "giay": "s"}[m], phuong_an=ten,
                ghi_chu=f"train {n_train} dong 2024, test {n_test} dong 2025")
        print(f"{ten:<22} RMSE {kq[ten]['rmse']:.5f}  MAE {kq[ten]['mae']:.5f}  R2 {kq[ten]['r2']:.3f}  ({giay:.0f}s)", flush=True)

    danh_gia("khi_hau_o_thang", test.withColumn("pred", F.col("clim")), 0.0)
    t1 = time.time()
    lr = Pipeline(stages=[va, LinearRegression(featuresCol="features", labelCol="co_tb", predictionCol="pred")]).fit(train)
    danh_gia("linear_regression", lr.transform(test), time.time() - t1)
    t1 = time.time()
    gbt = Pipeline(stages=[va, GBTRegressor(featuresCol="features", labelCol="co_tb", predictionCol="pred",
                                            maxIter=40, maxDepth=6, stepSize=0.1, subsamplingRate=0.8, seed=7)]).fit(train)
    du_doan = gbt.transform(test).cache()
    danh_gia("gbt", du_doan, time.time() - t1)
    quan_trong = sorted(zip(dac_trung, gbt.stages[-1].featureImportances.toArray()), key=lambda t: -t[1])
    for ten, v in quan_trong:
        ghi("05", "hoi_quy", "do_quan_trong", round(float(v), 4), "", phuong_an="gbt", nhan=ten)
    luu(spark.createDataFrame([(k, float(v)) for k, v in quan_trong], "dac_trung string, do_quan_trong double"), "hoi_quy_dac_trung")
    luu(spark.createDataFrame([(k, v["rmse"], v["mae"], v["r2"], v["giay"], n_train, n_test) for k, v in kq.items()],
                              "mo_hinh string, rmse double, mae double, r2 double, giay_huan_luyen double, so_dong_train long, so_dong_test long"),
        "hoi_quy_ket_qua")
    vung = (du_doan.where("ty_le_dat_vn >= 0.5")
            .withColumn("vung_x", F.when(F.col("vung_trong_tam").isin("Tây Bắc", "Hà Nội", "TP.HCM", "ĐBSCL"),
                                         F.col("vung_trong_tam")))
            )
    cot = [F.avg("co_tb").alias("co_thuc_te"), F.avg("pred").alias("co_gbt"), F.avg("clim").alias("co_khi_hau"),
           F.count(F.lit(1)).alias("so_o")]
    vn = vung.groupBy("ngay").agg(*cot).withColumn("vung", F.lit("Cả nước"))
    vt = vung.where(F.col("vung_x").isNotNull()).groupBy("ngay", F.col("vung_x").alias("vung")).agg(*cot)
    luu(vn.unionByName(vt).orderBy("ngay", "vung"), "hoi_quy_vung_ngay")
    ghi("05", "hoi_quy", "thoi_gian", round(time.time() - t0, 1), "s")
    train.unpersist(); test.unpersist(); du_doan.unpersist()


def nguong(on, o, o3):
    t0 = time.time()
    d = on.withColumn("tn", F.month("ngay"))
    p_o = d.groupBy("o_lat", "o_lon", "tn").agg(F.expr("percentile_approx(co_tb, 0.95)").alias("p95_o"),
                                                 F.count(F.lit(1)).alias("so_quan_sat"))
    vung_col = F.coalesce(F.when(F.col("vung") != "", F.col("vung")), F.lit("ngoai_vn"))
    p_v = d.withColumn("vung_n", vung_col).groupBy("vung_n", "tn").agg(F.expr("percentile_approx(co_tb, 0.95)").alias("p95_vung"))
    o_l = d.select("o_lat", "o_lon", vung_col.alias("vung_n")).distinct()
    ng = (p_o.join(o_l, ["o_lat", "o_lon"]).join(p_v, ["vung_n", "tn"])
          .withColumn("nguong", F.when(F.col("so_quan_sat") >= 10, F.col("p95_o")).otherwise(F.col("p95_vung")))
          .withColumn("nguon_nguong", F.when(F.col("so_quan_sat") >= 10, "o_thang").otherwise("vung_thang"))
          .select("o_lat", "o_lon", F.col("tn").alias("thang_trong_nam"), "nguong", "so_quan_sat", "nguon_nguong",
                  "p95_o", "p95_vung", F.col("vung_n").alias("vung")))
    ng.write.mode("overwrite").parquet(f"{HDFS}/output/nguong_p95")   # GĐ06 đọc bảng này
    ng = spark.read.parquet(f"{HDFS}/output/nguong_p95")
    luu(ng, "nguong_p95", csv=False)
    tong = ng.count()
    ti_le_vung = ng.where("nguon_nguong = 'vung_thang'").count() / tong
    ghi("05", "nguong", "so_o_thang", tong, "o-thang")
    ghi("05", "nguong", "ti_le_dung_nguong_vung", round(100 * ti_le_vung, 1), "%", ghi_chu="o-thang co < 10 quan sat")
    kt = (them_chay_tre(d, o, o3).join(ng.select("o_lat", "o_lon", F.col("thang_trong_nam").alias("tn"), "nguong"),
                                        ["o_lat", "o_lon", "tn"])
          .withColumn("vuot", F.col("co_tb") > F.col("nguong"))
          .withColumn("co_chay_gan", (F.col("chay3_t0") + F.col("chay3_t1") + F.col("chay3_t2")) > 0)
          .withColumn("vung_x", F.coalesce(F.when(F.col("vung_trong_tam") != "", F.col("vung_trong_tam")), F.lit("khác"))))
    kq = (kt.where("ty_le_dat_vn >= 0.5").groupBy("vuot").agg(F.count(F.lit(1)).alias("n"),
                                                             F.avg(F.col("co_chay_gan").cast("int")).alias("ti_le_co_chay_gan"))
          .collect())
    for r in kq:
        pa = "vuot_nguong" if r["vuot"] else "binh_thuong"
        ghi("05", "nguong", "ti_le_co_chay_gan", round(100 * r["ti_le_co_chay_gan"], 2), "%", phuong_an=pa,
            ghi_chu=f"n={r['n']}; chay trong 3x3 o, 0-2 ngay truoc; o >= 50% dat VN")
        ghi("05", "nguong", "so_o_ngay", r["n"], "o-ngay", phuong_an=pa)
        print(f"{pa}: {r['n']:,} o-ngay, co chay gan {100 * r['ti_le_co_chay_gan']:.1f}%", flush=True)
    thang = (kt.where("ty_le_dat_vn >= 0.5 AND vuot").groupBy("thang", "vung_x")
             .agg(F.count(F.lit(1)).alias("so_o_ngay_vuot"), F.avg(F.col("co_chay_gan").cast("int")).alias("ti_le_co_chay_gan"))
             .withColumnRenamed("vung_x", "vung").orderBy("thang", "vung"))
    luu(thang, "bat_thuong_thang")
    ghi("05", "nguong", "thoi_gian", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phan", nargs="*", default=["tuong_quan", "kmeans", "hoi_quy", "nguong"])
    ap.add_argument("--ti-le-mau", type=float, default=0.3, help="ti le mau train (2024) cho hoi quy")
    a = ap.parse_args()
    spark = SparkSession.builder.appName("co_vetinh_phan_tich_05").getOrCreate()
    on = spark.read.parquet(f"{HDFS}/o_ngay")
    o, o3 = chay_o_ngay()
    o, o3 = o.cache(), o3.cache()
    for p in a.phan:
        t = time.time()
        print(f"== {p}", flush=True)
        {"tuong_quan": lambda: tuong_quan(on, o, o3), "kmeans": lambda: kmeans(on, o),
         "hoi_quy": lambda: hoi_quy(on, o, o3, a.ti_le_mau), "nguong": lambda: nguong(on, o, o3)}[p]()
        print(f"== {p} xong {time.time() - t:.0f}s", flush=True)
    spark.stop()
