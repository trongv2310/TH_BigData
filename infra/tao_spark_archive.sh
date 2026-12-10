#!/bin/bash
# Nén thư mục jars của Spark một lần và đưa lên HDFS, để spark-submit --conf spark.yarn.archive=... không phải tải lại mỗi lần.
source "$(dirname "${BASH_SOURCE[0]}")/moi_truong.sh"
TAM=/tmp/spark-jars-3.5.1.zip
python3 - "$SPARK_HOME/jars" "$TAM" <<'PY'
import sys, zipfile, pathlib
src, out = pathlib.Path(sys.argv[1]), sys.argv[2]
with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:   # jar đã nén sẵn, chỉ đóng gói
    for f in sorted(src.glob("*.jar")):
        z.write(f, f.name)
PY
hdfs dfs -mkdir -p "$HDFS_GOC/he_thong"
hdfs dfs -put -f "$TAM" "$HDFS_GOC/he_thong/"
hdfs dfs -setrep 1 "$HDFS_GOC/he_thong/spark-jars-3.5.1.zip" > /dev/null   # 1 bản: 4 DataNode chung một ổ, thêm bản sao chỉ tốn đĩa
echo "$(du -m $TAM | cut -f1) MB -> $SPARK_ARCHIVE"
rm -f "$TAM"
