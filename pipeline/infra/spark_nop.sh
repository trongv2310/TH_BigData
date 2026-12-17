#!/bin/bash
# Nộp job Spark lên YARN với cấu hình chung của đồ án (jar Spark để sẵn trên HDFS, xem GĐ01).
#   bash pipeline/infra/spark_nop.sh pipeline/jobs/<job>.py [tham số của job]
# Biến tuỳ chọn: MASTER (mặc định yarn; ví dụ "local[4]"), SO_EXECUTOR (2), CORE (1), RAM_EXECUTOR (1g), RAM_DRIVER (1g), THEM="--conf ..."
source "$(dirname "${BASH_SOURCE[0]}")/moi_truong.sh"
JOB="$1"; shift
if [ "${MASTER:-yarn}" = yarn ]; then
  ARGS=(--master yarn --deploy-mode client --num-executors "${SO_EXECUTOR:-2}" --executor-cores "${CORE:-1}"
        --executor-memory "${RAM_EXECUTOR:-1g}" --conf "spark.yarn.archive=$SPARK_ARCHIVE"
        # container YARN không có HOME của người dùng nên không thấy thư viện cài bằng pip --user (pyarrow, pandas, h5py)
        --conf "spark.executorEnv.HOME=$HOME" --conf "spark.executorEnv.PYTHONPATH=$(python3 -m site --user-site)"
        --conf "spark.yarn.appMasterEnv.HOME=$HOME")
else
  ARGS=(--master "$MASTER")
fi
# job streaming cần jar Spark–Kafka (đã có sẵn trong ~/.ivy2/jars từ đồ án trước, không phải tải)
case "$JOB" in *stream/*) IV=$HOME/.ivy2/jars; ARGS+=(--jars "$IV/org.apache.spark_spark-sql-kafka-0-10_2.12-3.5.1.jar,$IV/org.apache.spark_spark-token-provider-kafka-0-10_2.12-3.5.1.jar,$IV/org.apache.kafka_kafka-clients-3.4.1.jar,$IV/org.apache.commons_commons-pool2-2.11.1.jar");; esac
cd "$GOC_DO_AN" && spark-submit "${ARGS[@]}" --driver-memory "${RAM_DRIVER:-1g}" \
  --conf spark.sql.session.timeZone=UTC --conf spark.ui.showConsoleProgress=false \
  --conf spark.sql.parquet.compression.codec=zstd $THEM "$JOB" "$@"   # zstd: QD-008
