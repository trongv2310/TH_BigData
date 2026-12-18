#!/bin/bash
# Bật/tắt demo streaming bằng một lệnh (trong WSL):
#   bash pipeline/infra/demo_stream.sh bat_that    # dữ liệu thật: HDFS + YARN + Kafka, consumer Spark, producer NRT (hỏi NASA mỗi 10 phút)
#   bash pipeline/infra/demo_stream.sh bat         # phát lại (dự phòng): consumer Spark (trigger 10 s), producer phát lại chậm, lặp
#   bash pipeline/infra/demo_stream.sh trang_thai  # đang chạy chế độ nào, granule thật gần nhất, cảnh báo mới nhất
#   bash pipeline/infra/demo_stream.sh tat         # dừng producer, consumer, Kafka (HDFS, YARN vẫn chạy; tắt hẳn: tat.sh)
# Biến: THANG (tháng phát lại, mặc định 2025-03), TOC_DO (bản ghi/giây, mặc định 1000: cả tháng ~6,5 phút);
#       CHU_KY (giây giữa hai lần hỏi CMR, mặc định 600), NAP_BU_NGAY (số ngày nạp bù lúc bật, mặc định 3);
#       PY_DU_BAO (Python Windows có scikit-learn để chạy dự báo 1–3 ngày sau mỗi lượt bay thật, GĐ10; không có thì bỏ qua dự báo).
# Hai chế độ dùng chung topic co_vetinh_s5p nên chỉ chạy một chế độ: bật chế độ này sẽ dừng chế độ kia trước.
# Chạy được cả từ PowerShell một dòng: wsl -d Ubuntu-22.04 -- bash -c "cd /mnt/f/HK1_Nam04/TH_BigData && bash pipeline/infra/demo_stream.sh bat_that"
# (producer, consumer chạy bằng setsid -f: tách khỏi phiên wsl.exe nên không bị WSL dừng theo khi lệnh một dòng kết thúc).
source "$(dirname "${BASH_SOURCE[0]}")/kafka_chung.sh"
cd "$GOC_DO_AN"
CHE_DO=data/app/stream/che_do.json
ghi_che_do() { mkdir -p data/app/stream; printf '{"che_do": "%s", "luc": "%s"}\n' "$1" "$(date -Iseconds)" > "$CHE_DO"; }
dung_luong() {   # dừng producer, consumer của cả hai chế độ (giữ Kafka)
  pkill -f producer_phat_lai.py; pkill -f producer_nrt.py; pkill -f consumer_canh_bao.py; pkill -f du_bao/tu_dong.sh
  for id in $(yarn application -list 2>/dev/null | grep co_vetinh_stream | awk '{print $1}'); do yarn application -kill "$id" > /dev/null 2>&1; done
}
bat_consumer() {   # bat_consumer <thư mục ra> <phương án>
  setsid -f nohup bash pipeline/infra/spark_nop.sh pipeline/stream/consumer_canh_bao.py --trigger "10 seconds" \
    --bat-dau latest --phuong-an "$2" --ra "$1" > /tmp/co_vetinh_demo_consumer.log 2>&1 < /dev/null
  cho_dong /tmp/co_vetinh_demo_consumer.log STREAM_SAN_SANG 240 || { echo "!! consumer chưa lên sau 240 s, xem /tmp/co_vetinh_demo_consumer.log"; exit 1; }
}
bat_du_bao() {   # dự báo 1–3 ngày chạy lại sau mỗi lượt bay thật mới (pipeline/du_bao/tu_dong.sh)
  export PY_DU_BAO="${PY_DU_BAO:-/mnt/c/Users/Trong/AppData/Local/Programs/Python/Python313/python.exe}"
  if [ ! -x "$PY_DU_BAO" ]; then echo "(Bỏ qua dự báo tự động: không thấy Python có scikit-learn ở PY_DU_BAO=$PY_DU_BAO)"; return; fi
  pkill -f du_bao/tu_dong.sh
  setsid -f nohup bash pipeline/du_bao/tu_dong.sh > /tmp/co_vetinh_du_bao.log 2>&1 < /dev/null
}
kiem_tra() {   # kiem_tra <tên producer> <log producer>
  sleep 3
  loi=0
  pgrep -f "$1" > /dev/null || { echo "!! producer đã dừng. Log:"; tail -5 "$2"; loi=1; }
  pgrep -f consumer_canh_bao.py > /dev/null || { echo "!! consumer đã dừng. Log:"; tail -5 /tmp/co_vetinh_demo_consumer.log; loi=1; }
  [ "$loi" = 1 ] && { echo "!! Demo KHÔNG chạy. Tắt phần còn lại: bash pipeline/infra/demo_stream.sh tat"; exit 1; }
  app=$(yarn application -list 2>/dev/null | awk '/co_vetinh_stream/ {print $1; exit}')
}
case "${1:-}" in
  bat)
    pgrep -f 'producer_nrt.py|consumer_canh_bao.py' > /dev/null && { echo "Đang chạy một chế độ khác, dừng trước..."; dung_luong; sleep 3; }
    KAFKA=1 bash pipeline/infra/bat.sh || exit 1
    tao_topic co_vetinh_s5p 3; tao_topic co_vetinh_canh_bao 1
    # setsid -f: fork rồi tách phiên ngay; không dùng "&" vì khi script thoát sớm, tiến trình con chưa kịp tách sẽ bị WSL dừng
    bat_consumer data/app/stream demo
    setsid -f nohup python3 pipeline/stream/producer_phat_lai.py --thang "${THANG:-2025-03}" --toc-do "${TOC_DO:-1000}" --lap \
      > /tmp/co_vetinh_demo_producer.log 2>&1 < /dev/null
    kiem_tra producer_phat_lai.py /tmp/co_vetinh_demo_producer.log
    ghi_che_do phat_lai
    echo "Demo PHÁT LẠI ${THANG:-2025-03} đang chạy (producer, consumer đã kiểm sau 3 s). Cảnh báo: data/app/stream/canh_bao.jsonl; số đo: data/app/stream/so_do_stream.jsonl"
    echo "YARN UI http://localhost:8088 · Spark UI http://localhost:8088/proxy/${app:-<application_id>}/ · log /tmp/co_vetinh_demo_*.log" ;;
  bat_that)
    pgrep -f 'producer_phat_lai.py|consumer_canh_bao.py' > /dev/null && { echo "Đang chạy một chế độ khác, dừng trước..."; dung_luong; sleep 3; }
    KAFKA=1 bash pipeline/infra/bat.sh || exit 1
    tao_topic co_vetinh_s5p 3; tao_topic co_vetinh_canh_bao 1
    mkdir -p data/app/stream/nrt
    bat_consumer data/app/stream/nrt nrt
    setsid -f nohup python3 pipeline/stream/producer_nrt.py --chu-ky "${CHU_KY:-600}" --nap-bu-ngay "${NAP_BU_NGAY:-3}" \
      > /tmp/co_vetinh_nrt_producer.log 2>&1 < /dev/null
    cho_dong /tmp/co_vetinh_nrt_producer.log "producer NRT bat" 30 || true
    kiem_tra producer_nrt.py /tmp/co_vetinh_nrt_producer.log
    bat_du_bao
    ghi_che_do nrt
    echo "Demo DỮ LIỆU THẬT đang chạy: hỏi NASA CMR mỗi ${CHU_KY:-600} s, nạp bù ${NAP_BU_NGAY:-3} ngày (tải ~30 s mỗi file, chạy nền)."
    echo "Tiến độ: tail -f /tmp/co_vetinh_nrt_producer.log · trạng thái: bash pipeline/infra/demo_stream.sh trang_thai"
    echo "Dự báo 1–3 ngày tự chạy lại sau mỗi lượt bay mới: data/app/stream/nrt/du_bao_lich_su.jsonl, log /tmp/co_vetinh_du_bao.log"
    echo "YARN UI http://localhost:8088 · Spark UI http://localhost:8088/proxy/${app:-<application_id>}/" ;;
  trang_thai)
    che_do=$(python3 -c "import json;print(json.load(open('$CHE_DO'))['che_do'])" 2>/dev/null || echo "chưa bật lần nào")
    echo "Chế độ: $che_do"
    pgrep -f producer_nrt.py > /dev/null && echo "producer dữ liệu thật: chạy" || echo "producer dữ liệu thật: tắt"
    pgrep -f producer_phat_lai.py > /dev/null && echo "producer phát lại: chạy" || echo "producer phát lại: tắt"
    pgrep -f consumer_canh_bao.py > /dev/null && echo "consumer: chạy" || echo "consumer: tắt"
    pgrep -f du_bao/tu_dong.sh > /dev/null && echo "dự báo tự động: chạy" || echo "dự báo tự động: tắt"
    [ -f data/app/stream/nrt/du_bao_lich_su.jsonl ] && echo "Dự báo gần nhất: $(tail -1 data/app/stream/nrt/du_bao_lich_su.jsonl | cut -c1-160)"
    if [ "$che_do" = nrt ] || [ -f data/app/stream/nrt/trang_thai.json ]; then
      python3 pipeline/tools/tong_ket_nrt.py --ngan
    fi
    if [ "$che_do" = phat_lai ]; then
      echo "Số cảnh báo phát lại: $(wc -l < data/app/stream/canh_bao.jsonl 2>/dev/null || echo 0)"
      tail -3 data/app/stream/canh_bao.jsonl 2>/dev/null
      tail -1 data/app/stream/so_do_stream.jsonl 2>/dev/null
    fi ;;
  tat)
    dung_luong
    pgrep -f '[k]afka.Kafka' > /dev/null && kafka_lenh kafka-server-stop.sh
    ghi_che_do tat
    echo "Đã tắt demo streaming." ;;
  *) echo "Dùng: bash pipeline/infra/demo_stream.sh bat_that|bat|trang_thai|tat"; exit 1 ;;
esac
