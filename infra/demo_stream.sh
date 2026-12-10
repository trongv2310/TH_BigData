#!/bin/bash
# Bật/tắt demo streaming bằng một lệnh (trong WSL):
#   bash pipeline/infra/demo_stream.sh bat         # HDFS + YARN + Kafka, consumer Spark (trigger 10 s), producer phát lại chậm, lặp
#   bash pipeline/infra/demo_stream.sh trang_thai  # xem cảnh báo mới nhất
#   bash pipeline/infra/demo_stream.sh tat         # dừng producer, consumer, Kafka (HDFS, YARN vẫn chạy; tắt hẳn: tat.sh)
# Biến: THANG (tháng phát lại, mặc định 2025-03), TOC_DO (bản ghi/giây, mặc định 1000: cả tháng ~6,5 phút).
# Chạy được cả từ PowerShell một dòng: wsl -d Ubuntu-22.04 -- bash -c "cd /mnt/f/HK1_Nam04/TH_BigData && bash pipeline/infra/demo_stream.sh bat"
# (producer, consumer chạy bằng setsid -f: tách khỏi phiên wsl.exe nên không bị WSL dừng theo khi lệnh một dòng kết thúc).
source "$(dirname "${BASH_SOURCE[0]}")/kafka_chung.sh"
cd "$GOC_DO_AN"
case "${1:-}" in
  bat)
    KAFKA=1 bash pipeline/infra/bat.sh || exit 1
    tao_topic co_vetinh_s5p 3; tao_topic co_vetinh_canh_bao 1
    # setsid -f: fork rồi tách phiên ngay; không dùng "&" vì khi script thoát sớm, tiến trình con chưa kịp tách sẽ bị WSL dừng
    setsid -f nohup bash pipeline/infra/spark_nop.sh pipeline/stream/consumer_canh_bao.py --trigger "10 seconds" \
      --bat-dau latest --phuong-an demo > /tmp/co_vetinh_demo_consumer.log 2>&1 < /dev/null
    cho_dong /tmp/co_vetinh_demo_consumer.log STREAM_SAN_SANG 240 || { echo "!! consumer chưa lên sau 240 s, xem /tmp/co_vetinh_demo_consumer.log"; exit 1; }
    setsid -f nohup python3 pipeline/stream/producer_phat_lai.py --thang "${THANG:-2025-03}" --toc-do "${TOC_DO:-1000}" --lap \
      > /tmp/co_vetinh_demo_producer.log 2>&1 < /dev/null
    sleep 3
    loi=0
    pgrep -f producer_phat_lai.py > /dev/null || { echo "!! producer đã dừng. Log:"; tail -5 /tmp/co_vetinh_demo_producer.log; loi=1; }
    pgrep -f consumer_canh_bao.py > /dev/null || { echo "!! consumer đã dừng. Log:"; tail -5 /tmp/co_vetinh_demo_consumer.log; loi=1; }
    [ "$loi" = 1 ] && { echo "!! Demo KHÔNG chạy. Tắt phần còn lại: bash pipeline/infra/demo_stream.sh tat"; exit 1; }
    app=$(yarn application -list 2>/dev/null | awk '/co_vetinh_stream/ {print $1; exit}')
    echo "Demo đang chạy (producer, consumer đã kiểm sau 3 s). Cảnh báo: data/app/stream/canh_bao.jsonl; số đo: data/app/stream/so_do_stream.jsonl"
    echo "YARN UI http://localhost:8088 · Spark UI http://localhost:8088/proxy/${app:-<application_id>}/ · log /tmp/co_vetinh_demo_*.log" ;;
  trang_thai)
    pgrep -f producer_phat_lai.py > /dev/null && echo "producer: chạy" || echo "producer: tắt"
    pgrep -f consumer_canh_bao.py > /dev/null && echo "consumer: chạy" || echo "consumer: tắt"
    echo "Số cảnh báo: $(wc -l < data/app/stream/canh_bao.jsonl 2>/dev/null || echo 0)"
    tail -3 data/app/stream/canh_bao.jsonl 2>/dev/null
    tail -1 data/app/stream/so_do_stream.jsonl 2>/dev/null ;;
  tat)
    pkill -f producer_phat_lai.py
    pkill -f consumer_canh_bao.py
    for id in $(yarn application -list 2>/dev/null | grep co_vetinh_stream | awk '{print $1}'); do yarn application -kill "$id" > /dev/null 2>&1; done
    pgrep -f '[k]afka.Kafka' > /dev/null && kafka_lenh kafka-server-stop.sh
    echo "Đã tắt demo streaming." ;;
  *) echo "Dùng: bash pipeline/infra/demo_stream.sh bat|trang_thai|tat"; exit 1 ;;
esac
