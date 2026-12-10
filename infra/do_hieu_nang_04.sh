#!/bin/bash
# GĐ04: thí nghiệm hiệu năng job xu_ly_o_ngay.py. Mỗi cấu hình chạy LAP lần (mặc định 3), ghi thoi_gian_job + thoi_gian_tong.
#   E1 shuffle_partitions: 200 / 48 / 12, bật và tắt AQE (2 executor × 1 core × 1 GB)
#   E2 so_executor: 1 / 2 / 3 executor × 1 core × 640 MB trên YARN, và local[4]
source "$(dirname "${BASH_SOURCE[0]}")/moi_truong.sh"
LAP="${LAP:-3}"; JOB=pipeline/jobs/xu_ly_o_ngay.py; RA=hdfs://localhost:9000/co_vetinh/thi_nghiem/o_ngay
chay() {   # chay <thi_nghiem> <phuong_an> [biến môi trường cho spark_nop]...
  local tn=$1 pa=$2; shift 2
  for i in $(seq 1 "$LAP"); do
    t0=$(bay_gio)
    env "$@" bash "$GOC_DO_AN/pipeline/infra/spark_nop.sh" $JOB --ra $RA --ghi-so-do "$tn" --phuong-an "$pa" > /tmp/co_vetinh_04.log 2>&1 \
      || { echo "!! $pa lan $i loi"; grep -E "Error|Exception" /tmp/co_vetinh_04.log | tail -3; continue; }
    t1=$(bay_gio)
    ghi_so_do 04 "$tn" thoi_gian_tong "$(tru $t1 $t0)" s "$pa" "" "spark-submit toi khi xong, gom khoi dong"
    echo "$tn $pa lan $i: tong $(tru $t1 $t0)s | $(grep -o 'KET_QUA.*' /tmp/co_vetinh_04.log)"
  done
}
if [ "${E1:-1}" = 1 ]; then
  for aqe in true false; do for p in 200 48 12; do
    chay shuffle_partitions "p${p}_aqe_${aqe}" THEM="--conf spark.sql.shuffle.partitions=$p --conf spark.sql.adaptive.enabled=$aqe"
  done; done
fi
if [ "${E2:-1}" = 1 ]; then
  for n in 1 2 3; do chay so_executor "yarn_${n}_executor" SO_EXECUTOR=$n RAM_EXECUTOR=640m; done
  chay so_executor local4 MASTER="local[4]" RAM_DRIVER=2g
fi
hdfs dfs -rm -r -f -skipTrash /co_vetinh/thi_nghiem/o_ngay > /dev/null
