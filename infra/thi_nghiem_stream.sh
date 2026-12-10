#!/bin/bash
# GĐ06: thí nghiệm streaming. Phát lại 1 tháng S5P (mặc định 03/2025) qua Kafka, consumer Spark Structured Streaming trên YARN.
#   trigger_5s  : trigger 5 s,  producer 5.000 bản ghi/s
#   trigger_30s : trigger 30 s, producer 5.000 bản ghi/s
#   toi_da_5s   : trigger 5 s,  producer nhanh nhất có thể (đo thông lượng)
source "$(dirname "${BASH_SOURCE[0]}")/kafka_chung.sh"
export GHI_SO_DO=1
THANG="${THANG:-2025-03}"
KAFKA=1 bash "$GOC_DO_AN/pipeline/infra/bat.sh" > /dev/null || exit 1
tao_topic co_vetinh_s5p 3; tao_topic co_vetinh_canh_bao 1
cd "$GOC_DO_AN"
# CAU_HINH: danh sách "tên|trigger|tốc độ" cách nhau bởi dấu ;   RA: thư mục consumer ghi JSONL (mặc định data/app/stream)
IFS=';' read -ra DS <<< "${CAU_HINH:-trigger_5s|5 seconds|5000;trigger_30s|30 seconds|5000;toi_da_5s|5 seconds|0}"
for cfg in "${DS[@]}"; do
  IFS='|' read -r pa trig toc <<< "$cfg"
  LOG=/tmp/co_vetinh_stream_$pa.log
  bash pipeline/infra/spark_nop.sh pipeline/stream/consumer_canh_bao.py --trigger "$trig" --bat-dau latest \
    --dung-khi-ranh 45 --thi-nghiem stream --phuong-an "$pa" --ra "${RA:-$GOC_DO_AN/data/app/stream}" > "$LOG" 2>&1 &
  cho_dong "$LOG" STREAM_SAN_SANG 240 || { echo "!! consumer $pa khong len"; tail -20 "$LOG"; exit 1; }
  sleep 8
  python3 pipeline/stream/producer_phat_lai.py --thang "$THANG" --toc-do "$toc" --thi-nghiem stream --phuong-an "$pa" | grep KET_QUA
  wait
  grep -E "KET_QUA|Exception" "$LOG" | head -3
done
