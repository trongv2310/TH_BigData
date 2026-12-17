#!/bin/bash
# Thí nghiệm GĐ01: thời gian chạy job kiểm tra theo 3 cách, mỗi cách LAP lần (mặc định 3), ghi vào metrics.
#   local4        : spark-submit --master local[4]
#   yarn_mac_dinh : --master yarn, Spark tự nén và tải thư mục jars lên HDFS mỗi lần submit
#   yarn_archive  : --master yarn --conf spark.yarn.archive=<zip trên HDFS>
source "$(dirname "${BASH_SOURCE[0]}")/moi_truong.sh"
LAP="${LAP:-3}"; JOB="$GOC_DO_AN/pipeline/jobs/kiem_tra_spark.py"
YARN_CHUNG=(--master yarn --deploy-mode client --num-executors 2 --executor-cores 1 --executor-memory 1g --driver-memory 1g)
for pa in ${PHUONG_AN:-local4 yarn_mac_dinh yarn_archive}; do
  case $pa in
    local4) args=(--master "local[4]" --driver-memory 1g) ;;
    yarn_mac_dinh) args=("${YARN_CHUNG[@]}") ;;
    yarn_archive) args=("${YARN_CHUNG[@]}" --conf "spark.yarn.archive=$SPARK_ARCHIVE") ;;
  esac
  for i in $(seq 1 "$LAP"); do
    t0=$(bay_gio)
    spark-submit "${args[@]}" "$JOB" > "/tmp/co_vetinh_pi_${pa}_$i.log" 2>&1 || { echo "!! $pa lần $i lỗi, xem /tmp/co_vetinh_pi_${pa}_$i.log"; continue; }
    t1=$(bay_gio)
    echo "$pa lần $i: $(tru $t1 $t0) s | $(grep -h 'PI ~' /tmp/co_vetinh_pi_${pa}_$i.log)"
    ghi_so_do 01 spark_pi thoi_gian_chay "$(tru $t1 $t0)" s "${pa}${HAU_TO:-}" "" "spark-submit toi khi ket thuc; pi 4 trieu mau + ghi/doc 100k dong HDFS"
  done
done
