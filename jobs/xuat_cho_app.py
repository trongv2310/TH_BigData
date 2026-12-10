"""
Xuất dữ liệu cho app dashboard ra Windows: data/app/ (Parquet; bảng nhỏ có thêm bản JSON) + danh_muc.json.
Đọc từ HDFS /co_vetinh/ (kết quả GĐ03–GĐ04; các giai đoạn sau thêm bảng vào DANH_SACH bên dưới).
Mô tả từng file: docs/du-lieu-app.md. Chạy lại sau mỗi giai đoạn:

    bash pipeline/infra/spark_nop.sh pipeline/jobs/xuat_cho_app.py            # mọi bảng
    bash pipeline/infra/spark_nop.sh pipeline/jobs/xuat_cho_app.py --chi co_ngay_vung luoi_thang

Bảng lớn (o_ngay) chép nguyên thư mục Parquet bằng `hdfs dfs -get`; bảng nhỏ gom về driver rồi ghi bằng pyarrow.
"""
import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

GOC = Path(__file__).resolve().parents[2]
RA = GOC / "data" / "app"
HDFS = "hdfs://localhost:9000/co_vetinh"
JSON_TOI_DA = 30_000   # bảng ít dòng hơn mức này thì ghi thêm bản .json (mảng bản ghi) cho app web đọc thẳng
VUNG_TT = ["Tây Bắc", "Hà Nội", "TP.HCM", "ĐBSCL"]


def o_ngay(spark):
    return spark.read.parquet(f"{HDFS}/o_ngay")


def o_luoi(spark):
    return (spark.read.option("header", True).option("inferSchema", True).csv(f"{HDFS}/raw/ranh_gioi/o_luoi_0.1.csv"))


def co_ngay_vung(spark):
    """CO trung bình theo ngày cho cả nước và 4 vùng trọng tâm (ô có >= 50% đất liền VN)."""
    on = o_ngay(spark).where("ty_le_dat_vn >= 0.5")
    cot = [F.avg("co_tb").alias("co_tb"), F.expr("percentile_approx(co_tb, 0.5)").alias("co_trung_vi"),
           F.max("co_tb").alias("co_max"), F.count(F.lit(1)).alias("so_o"), F.sum("so_diem_anh").alias("so_diem_anh"),
           F.sum("so_diem_chay").alias("so_diem_chay"), F.avg("mua_ngay").alias("mua_tb_mm"),
           F.avg("toc_do_gio").alias("gio_tb_ms"), F.avg("nhiet_do").alias("nhiet_do_tb_c")]
    ca_nuoc = on.groupBy("ngay").agg(*cot).withColumn("vung", F.lit("Cả nước"))
    vung = on.where(F.col("vung_trong_tam").isin(VUNG_TT)).groupBy("ngay", F.col("vung_trong_tam").alias("vung")).agg(*cot)
    return ca_nuoc.unionByName(vung).orderBy("ngay", "vung")


def co_thang_vung(spark):
    """Bảng vùng × tháng (GĐ04, Spark SQL): 4 vùng trọng tâm + cả nước, và 6 vùng kinh tế - xã hội."""
    a = spark.read.parquet(f"{HDFS}/output/vung_thang").withColumn("loai_vung", F.lit("trong_tam"))
    b = (spark.read.parquet(f"{HDFS}/output/vung6_thang").withColumn("loai_vung", F.lit("vung6"))
         .withColumn("so_diem_anh", F.lit(None).cast("long")).withColumn("co_p95", F.lit(None).cast("double"))
         .withColumn("mua_tb", F.lit(None).cast("double")).withColumn("gio_tb", F.lit(None).cast("double")))
    return a.unionByName(b).orderBy("loai_vung", "vung", "thang")


def luoi_thang(spark):
    """Ô lưới 0,1° × tháng cho bản đồ: CO trung bình, số ngày có dữ liệu, điểm cháy trong ngày có CO."""
    on = o_ngay(spark)
    return (on.groupBy("thang", "o_lat", "o_lon")
            .agg(F.avg("co_tb").alias("co_tb"), F.count(F.lit(1)).alias("so_ngay_co_du_lieu"),
                 F.sum("so_diem_anh").alias("so_diem_anh"), F.sum("so_diem_chay").alias("so_diem_chay"))
            .withColumn("lat_tam", F.round(8.2 + (F.col("o_lat") + 0.5) * 0.1, 3))
            .withColumn("lon_tam", F.round(102.1 + (F.col("o_lon") + 0.5) * 0.1, 3))
            .orderBy("thang", "o_lat", "o_lon"))


def luoi_mua(spark):
    return spark.read.parquet(f"{HDFS}/output/o_mua").orderBy("mua", "o_lat", "o_lon")


def diem_chay(spark):
    """Mọi điểm cháy FIRMS trong khung VN (2024–2025), gán ô lưới và vùng."""
    ol = o_luoi(spark).select("o_lat", "o_lon", "tinh", "vung", "vung_trong_tam", "ty_le_dat_vn")
    return (spark.read.parquet(f"{HDFS}/firms")
            .where("lat >= 8.2 AND lat <= 23.4 AND lon >= 102.1 AND lon <= 109.5")
            .withColumn("o_lat", F.floor((F.col("lat") - 8.2) / 0.1).cast("int"))
            .withColumn("o_lon", F.floor((F.col("lon") - 102.1) / 0.1).cast("int"))
            .join(F.broadcast(ol), ["o_lat", "o_lon"], "left")
            .select("lat", "lon", "thoi_gian_utc", "ngay_vn", "ve_tinh", "cam_bien", "do_tin_cay", "frp", "ngay_dem",
                    "nguon", "o_lat", "o_lon", "tinh", "vung", "vung_trong_tam")
            .orderBy("thoi_gian_utc"))


def chay_ngay_vung(spark):
    """Số điểm cháy và tổng FRP theo ngày giờ VN cho cả nước (đất liền VN), 4 vùng trọng tâm và 6 vùng."""
    d = diem_chay(spark).where("tinh IS NOT NULL AND tinh <> ''")
    cot = [F.count(F.lit(1)).alias("so_diem_chay"), F.sum("frp").alias("tong_frp"),
           F.sum(F.col("do_tin_cay").isin("n", "h").cast("int")).alias("so_diem_chay_tin_cay")]
    a = d.groupBy(F.col("ngay_vn").alias("ngay")).agg(*cot).withColumn("vung", F.lit("Cả nước")).withColumn("loai_vung", F.lit("ca_nuoc"))
    b = (d.where(F.col("vung_trong_tam").isin(VUNG_TT)).groupBy(F.col("ngay_vn").alias("ngay"), F.col("vung_trong_tam").alias("vung"))
         .agg(*cot).withColumn("loai_vung", F.lit("trong_tam")))
    c = d.groupBy(F.col("ngay_vn").alias("ngay"), "vung").agg(*cot).withColumn("loai_vung", F.lit("vung6"))
    return a.unionByName(b).unionByName(c).orderBy("ngay", "loai_vung", "vung")


def thoi_tiet_ngay(spark):
    """Thời tiết tóm tắt theo ngày giờ VN cho 137 điểm lưới 0,5°."""
    tt = spark.read.parquet(f"{HDFS}/weather").withColumn(
        "ngay", F.to_date(F.from_utc_timestamp("thoi_gian_utc", "Asia/Ho_Chi_Minh")))
    return (tt.groupBy("ngay", "ma_diem", "lat", "lon")
            .agg(F.avg("temperature_2m").alias("nhiet_do_tb_c"), F.max("temperature_2m").alias("nhiet_do_max_c"),
                 F.sum("precipitation").alias("mua_mm"), F.avg("relative_humidity_2m").alias("do_am_tb"),
                 F.avg("wind_speed_10m").alias("gio_tb_ms"), F.avg("cloud_cover").alias("may_tb"))
            .orderBy("ngay", "ma_diem"))


def cams_ngay(spark):
    """CO mô hình CAMS (μg/m³, gần mặt đất) trung bình theo ngày giờ VN, 42 điểm lưới 1°; để so với cột CO vệ tinh."""
    c = spark.read.parquet(f"{HDFS}/cams_co").withColumn(
        "ngay", F.to_date(F.from_utc_timestamp("thoi_gian_utc", "Asia/Ho_Chi_Minh")))
    return (c.groupBy("ngay", "ma_diem", "lat", "lon").agg(F.avg("carbon_monoxide").alias("co_cams_ugm3"))
            .orderBy("ngay", "ma_diem"))


def do_phu_ngay(spark):
    return spark.read.parquet(f"{HDFS}/output/do_phu_ngay").orderBy("ngay")


def ti_le_qa_thang(spark):
    return spark.read.parquet(f"{HDFS}/output/ti_le_qa_thang").orderBy("thang")


def bang_o_luoi(spark):
    return o_luoi(spark).orderBy("o_lat", "o_lon")


def gd05(ten):
    return lambda spark: spark.read.parquet(f"{HDFS}/output/gd05/{ten}")


DANH_SACH = {   # tên file -> (hàm, mô tả ngắn, nguồn)
    "tuong_quan": (gd05("tuong_quan"), "tuong quan Pearson lech CO vs diem chay 3x3 theo vung x mua x tre", "phan_tich_05.py (GD05)"),
    "cum_o": (gd05("cum_o"), "nhan cum K-Means cua tung o + ho so CO 12 thang", "phan_tich_05.py (GD05)"),
    "cum_tom_tat": (gd05("cum_tom_tat"), "tom tat tung cum: so o, CO theo thang, diem chay", "phan_tich_05.py (GD05)"),
    "hoi_quy_ket_qua": (gd05("hoi_quy_ket_qua"), "RMSE/MAE/R2 cua 3 mo hinh tren 2025", "phan_tich_05.py (GD05)"),
    "hoi_quy_dac_trung": (gd05("hoi_quy_dac_trung"), "do quan trong dac trung cua GBT", "phan_tich_05.py (GD05)"),
    "hoi_quy_vung_ngay": (gd05("hoi_quy_vung_ngay"), "CO 2025 theo ngay x vung: thuc te, GBT, khi hau", "phan_tich_05.py (GD05)"),
    "nguong_p95": (gd05("nguong_p95"), "nguong P95 o-thang dung cho canh bao", "phan_tich_05.py (GD05)"),
    "bat_thuong_thang": (gd05("bat_thuong_thang"), "so o-ngay vuot nguong theo thang x vung, ti le co chay gan", "phan_tich_05.py (GD05)"),
    "co_ngay_vung": (co_ngay_vung, "CO trung binh theo ngay: ca nuoc + 4 vung trong tam", "o_ngay (GD04)"),
    "co_thang_vung": (co_thang_vung, "CO theo thang x vung (trong tam va 6 vung KT-XH)", "output/vung_thang, vung6_thang (GD04)"),
    "luoi_thang": (luoi_thang, "o luoi 0,1 do x thang: CO trung binh, so ngay co du lieu (ban do)", "o_ngay (GD04)"),
    "luoi_mua": (luoi_mua, "o luoi 0,1 do x mua kho/mua mua", "output/o_mua (GD04)"),
    "diem_chay": (diem_chay, "moi diem chay FIRMS trong khung VN", "firms (GD03)"),
    "chay_ngay_vung": (chay_ngay_vung, "so diem chay theo ngay x vung", "firms (GD03)"),
    "thoi_tiet_ngay": (thoi_tiet_ngay, "thoi tiet tom tat theo ngay, 137 diem 0,5 do", "weather (GD03)"),
    "cams_ngay": (cams_ngay, "CO mo hinh CAMS theo ngay, 42 diem 1 do", "cams_co (GD03)"),
    "do_phu_ngay": (do_phu_ngay, "so o co du lieu CO moi ngay", "output/do_phu_ngay (GD04)"),
    "ti_le_qa_thang": (ti_le_qa_thang, "ti le diem anh dung duoc (qa) theo thang", "output/ti_le_qa_thang (GD04)"),
    "o_luoi": (bang_o_luoi, "bang o luoi 0,1 do: tinh, vung, ty le dat lien", "raw/ranh_gioi/o_luoi_0.1.csv"),
}


def ghi_bang(ten, df, danh_muc, mo_ta, nguon):
    t0 = time.time()
    pdf = df.toPandas()
    for c in pdf.columns:   # cột ngày (datetime.date) -> chuỗi 'YYYY-MM-DD' để app web đọc dễ
        mau = pdf[c].dropna()
        if pdf[c].dtype == object and len(mau) and isinstance(mau.iloc[0], dt.date):
            pdf[c] = pdf[c].map(lambda v: v.isoformat() if isinstance(v, dt.date) else v)
    bang = pa.Table.from_pandas(pdf, preserve_index=False)
    pq.write_table(bang, RA / f"{ten}.parquet", compression="zstd")
    tep = [f"{ten}.parquet"]
    if len(pdf) <= JSON_TOI_DA:
        pdf.to_json(RA / f"{ten}.json", orient="records", force_ascii=False, date_format="iso")
        tep.append(f"{ten}.json")
    danh_muc[ten] = {"tep": tep, "so_dong": len(pdf), "cot": {c: str(t) for c, t in zip(bang.schema.names, bang.schema.types)},
                     "mo_ta": mo_ta, "nguon": nguon,
                     "kb": round(sum((RA / t).stat().st_size for t in tep) / 1024, 1)}
    print(f"  {ten}: {len(pdf):,} dong, {danh_muc[ten]['kb']:,.0f} KB, {time.time() - t0:.1f}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chi", nargs="*", help="chi xuat cac bang nay")
    ap.add_argument("--khong-o-ngay", action="store_true", help="khong chep o_ngay day du (~107 MB)")
    a = ap.parse_args()
    RA.mkdir(parents=True, exist_ok=True)
    spark = SparkSession.builder.appName("co_vetinh_xuat_cho_app").getOrCreate()
    p_dm = RA / "danh_muc.json"
    danh_muc = json.loads(p_dm.read_text(encoding="utf-8")) if p_dm.exists() else {}
    danh_muc.pop("_chung", None)
    for ten, (ham, mo_ta, nguon) in DANH_SACH.items():
        if a.chi and ten not in a.chi:
            continue
        ghi_bang(ten, ham(spark), danh_muc, mo_ta, nguon)
    if not a.khong_o_ngay and (not a.chi or "o_ngay" in a.chi):
        dich = RA / "o_ngay"
        shutil.rmtree(dich, ignore_errors=True)
        t0 = time.time()
        subprocess.run(["hdfs", "dfs", "-get", "/co_vetinh/o_ngay", str(dich)], check=True)
        for f in dich.rglob("*"):   # bỏ file phụ của Hadoop
            if f.is_file() and (f.name.startswith(".") or f.name == "_SUCCESS"):
                f.unlink()
        n = spark.read.parquet(f"{HDFS}/o_ngay").count()
        danh_muc["o_ngay"] = {"tep": ["o_ngay/thang=YYYY-MM/*.parquet"], "so_dong": n,
                              "cot": {f.name: f.dataType.simpleString() for f in spark.read.parquet(f"{HDFS}/o_ngay").schema},
                              "mo_ta": "bang o-ngay day du (GD04), phan vung theo thang", "nguon": "HDFS /co_vetinh/o_ngay",
                              "kb": round(sum(f.stat().st_size for f in dich.rglob("*.parquet")) / 1024, 1)}
        print(f"  o_ngay: {n:,} dong, {danh_muc['o_ngay']['kb'] / 1024:,.1f} MB, {time.time() - t0:.1f}s", flush=True)
    for ten in ("gadm41_VNM_0.json",):   # đường biên VN cho bản đồ (GADM 4.1, có Hoàng Sa, Trường Sa)
        shutil.copyfile(GOC / "data" / "raw" / "ranh_gioi" / ten, RA / "ranh_gioi_vn.geojson")
    danh_muc["ranh_gioi_vn"] = {"tep": ["ranh_gioi_vn.geojson"], "so_dong": 1, "cot": {},
                                "mo_ta": "duong bien VN (GADM 4.1); ban do phai ghi chu QD. Hoang Sa (~16,5N 112E), QD. Truong Sa (~10N 114E) thuoc Viet Nam",
                                "nguon": "data/raw/ranh_gioi/gadm41_VNM_0.json",
                                "kb": round((RA / "ranh_gioi_vn.geojson").stat().st_size / 1024, 1)}
    for ten, mo_ta in (("canh_bao", "canh bao streaming (GD06, demo), moi dong 1 o-quy dao vuot nguong P95"),
                       ("so_do_stream", "so do tung micro-batch streaming (GD06, demo)"),
                       ("thi_nghiem/canh_bao", "canh bao cua 3 lan thi nghiem streaming (truong phuong_an chua co o file nay)"),
                       ("thi_nghiem/so_do_stream", "so do tung micro-batch cua 3 lan thi nghiem (trigger_5s, trigger_30s, toi_da_5s)"),
                       ("thi_nghiem/vn/canh_bao", "canh bao lan thi nghiem co mat na dat lien VN (trigger_5s_vn)"),
                       ("thi_nghiem/vn/so_do_stream", "so do micro-batch lan thi nghiem co mat na dat lien VN")):
        f = RA / "stream" / f"{ten}.jsonl"
        if f.exists():   # consumer streaming tự ghi file này; ở đây chỉ ghi vào danh mục
            danh_muc[f"stream_{ten.replace('/', '_')}"] = {"tep": [f"stream/{ten}.jsonl"], "so_dong": sum(1 for _ in open(f, encoding="utf-8")),
                                         "cot": {}, "mo_ta": mo_ta, "nguon": "pipeline/stream/consumer_canh_bao.py",
                                         "kb": round(f.stat().st_size / 1024, 1)}
    f = RA / "stream" / "kiem_cheo_ngay.json"
    if f.exists():
        danh_muc["stream_kiem_cheo_ngay"] = {"tep": ["stream/kiem_cheo_ngay.json"], "so_dong": len(json.loads(f.read_text(encoding="utf-8"))),
                                             "cot": {}, "mo_ta": "kiem cheo canh bao stream voi batch theo ngay (o dat lien VN)",
                                             "nguon": "pipeline/jobs/kiem_cheo_stream.py", "kb": round(f.stat().st_size / 1024, 1)}
    danh_muc["_chung"] = {"cap_nhat": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                          "tai_lieu": "docs/du-lieu-app.md", "so_do": "metrics/so_do.jsonl (app doc truc tiep)"}
    p_dm.write_text(json.dumps(danh_muc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"=> {p_dm}")
    spark.stop()


if __name__ == "__main__":
    main()
