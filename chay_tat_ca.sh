#!/bin/bash
# Chạy cả pipeline đồ án bằng một lệnh (trong WSL), từ dữ liệu thô tới bảng cho app:
#   02 tải    : S5P (Harmony), FIRMS, Open-Meteo thời tiết + CAMS. Chạy bằng Python Windows (có token, shapely) qua cmd.exe
#   03 lưu trữ: đưa data/raw lên HDFS (8 luồng), chuyển s5p_co / firms / weather / cams_co sang Parquet zstd, nhân bản 2
#   04 batch  : bảng o_ngay + tổng hợp Spark SQL
#   05 phân tích: tương quan, K-Means, hồi quy, ngưỡng P95
#   app       : xuất data/app/ cho dashboard
#   kt        : đếm lại số dòng mọi bảng, so với lần chạy trước
#
#   bash pipeline/chay_tat_ca.sh                          # tất cả (tải lại cần mạng, ~1,5 giờ riêng bước tải)
#   bash pipeline/chay_tat_ca.sh --bo-qua-tai             # dùng data/raw có sẵn (~25–30 phút)
#   bash pipeline/chay_tat_ca.sh --giai-doan 04,05,app,kt # chỉ chạy các giai đoạn này
#   bash pipeline/chay_tat_ca.sh --bo-qua-tai --tat-cum   # tắt cụm khi xong
# Mỗi bước ghi thời gian vào metrics/so_do.jsonl (giai đoạn 06, thí nghiệm chay_lai_toan_bo), log ở /tmp/co_vetinh_chay_tat_ca/.
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1
source pipeline/infra/moi_truong.sh
GD="02,03,04,05,app,kt"; BO_TAI=0; TAT_CUM=0
while [ $# -gt 0 ]; do
  case "$1" in
    --bo-qua-tai) BO_TAI=1 ;;
    --giai-doan) GD="$2"; shift ;;
    --tat-cum) TAT_CUM=1 ;;
    -h|--help) sed -n 2,16p "$0"; exit 0 ;;
    *) echo "Không hiểu tham số: $1"; exit 1 ;;
  esac
  shift
done
[ "$BO_TAI" = 1 ] && GD=$(echo ",$GD," | sed 's/,02,/,/g; s/^,//; s/,$//')
export GHI_SO_DO=1
export LAN_CHAY="$(date +%Y%m%d-%H%M%S)-chay-tat-ca"
LOG=/tmp/co_vetinh_chay_tat_ca; mkdir -p "$LOG"
co() { [[ ",$GD," == *",$1,"* ]]; }
T_DAU=$(bay_gio)

buoc() {   # buoc <tên> <lệnh...>: chạy, đo thời gian, ghi metrics, dừng hẳn nếu lỗi
  local ten=$1; shift
  local t0; t0=$(bay_gio)
  printf "  %-22s " "$ten"
  "$@" > "$LOG/$ten.log" 2>&1
  local rc=$? giay; giay=$(tru "$(bay_gio)" "$t0")
  ghi_so_do 06 chay_lai_toan_bo thoi_gian_buoc "$giay" s "" "$ten" "ma thoat $rc; giai doan $GD"
  if [ $rc -ne 0 ]; then
    echo "LỖI sau ${giay}s (mã $rc). 20 dòng cuối $LOG/$ten.log:"; tail -20 "$LOG/$ten.log"; exit 1
  fi
  echo "${giay}s  $(grep -hoE 'KET_QUA.*|KIEM_TRA.*' "$LOG/$ten.log" | head -1 | cut -c1-110)"
}
win() {    # chạy lệnh Python bên Windows tại thư mục đồ án
  cmd.exe /c "cd /d $(wslpath -w "$GOC_DO_AN") && $*" < /dev/null
}
put() {    # put <nguồn...> <đích HDFS>: 8 luồng, ghi đè
  hdfs dfs -mkdir -p "${@: -1}" && hdfs dfs -put -f -t 8 "$@"
}

echo "Chạy pipeline, giai đoạn: $GD (lần chạy $LAN_CHAY)"
buoc bat_cum bash pipeline/infra/bat.sh

if co 02; then
  echo "== 02 tải (Python Windows)"
  buoc tai_s5p win python pipeline\\thu_thap\\tai_s5p.py --tu 2024-01 --den 2025-12 --song-song 4 --cho-ket 240
  buoc tai_firms win python pipeline\\thu_thap\\tai_firms.py
  buoc tai_thoi_tiet win python pipeline\\thu_thap\\tai_open_meteo.py --loai thoi_tiet --buoc 0.5
  buoc tai_cams win python pipeline\\thu_thap\\tai_open_meteo.py --loai cams --buoc 1.0
fi

if co 03; then
  echo "== 03 lưu trữ"
  buoc put_raw_s5p put data/raw/s5p/20* /co_vetinh/raw/s5p
  buoc put_raw_khac bash -c "source pipeline/infra/moi_truong.sh; set -e
    hdfs dfs -mkdir -p /co_vetinh/raw/firms /co_vetinh/raw/ranh_gioi /co_vetinh/raw/open_meteo/thoi_tiet_0.5 /co_vetinh/raw/open_meteo/cams_1
    hdfs dfs -put -f -t 8 data/raw/firms/*.csv /co_vetinh/raw/firms/
    hdfs dfs -put -f data/raw/ranh_gioi/o_luoi_0.1.csv /co_vetinh/raw/ranh_gioi/
    hdfs dfs -put -f -t 8 data/raw/open_meteo/thoi_tiet_0.5/2024-01-01_2025-12-31/*.json /co_vetinh/raw/open_meteo/thoi_tiet_0.5/
    hdfs dfs -put -f -t 8 data/raw/open_meteo/cams_1/2024-01-01_2025-12-31/*.json /co_vetinh/raw/open_meteo/cams_1/"
  buoc chuyen_s5p bash pipeline/infra/spark_nop.sh pipeline/jobs/chuyen_s5p_parquet.py --ra hdfs:///co_vetinh/s5p_co --nen zstd
  buoc chuyen_firms bash pipeline/infra/spark_nop.sh pipeline/jobs/chuyen_firms_weather.py --nguon firms
  buoc chuyen_weather bash pipeline/infra/spark_nop.sh pipeline/jobs/chuyen_firms_weather.py --nguon weather --phan-vung thang
  buoc chuyen_cams bash pipeline/infra/spark_nop.sh pipeline/jobs/chuyen_firms_weather.py --nguon cams --phan-vung thang
  buoc nhan_ban_2 hdfs dfs -setrep -R -w 2 /co_vetinh/s5p_co /co_vetinh/firms /co_vetinh/weather
fi

if co 04; then
  echo "== 04 batch"
  buoc o_ngay bash pipeline/infra/spark_nop.sh pipeline/jobs/xu_ly_o_ngay.py --tong-hop
  buoc o_ngay_nhan_ban hdfs dfs -setrep -R -w 2 /co_vetinh/o_ngay
fi

if co 05; then
  echo "== 05 phân tích"
  buoc phan_tich env RAM_DRIVER=2g bash pipeline/infra/spark_nop.sh pipeline/jobs/phan_tich_05.py
fi

if co app; then
  echo "== xuất cho app"
  buoc xuat_app bash pipeline/infra/spark_nop.sh pipeline/jobs/xuat_cho_app.py
fi

if co kt; then
  echo "== kiểm số dòng"
  buoc kiem_tra bash pipeline/infra/spark_nop.sh pipeline/jobs/kiem_tra_so_dong.py
  grep -E "^  |^KIEM_TRA" "$LOG/kiem_tra.log"
fi

TONG=$(tru "$(bay_gio)" "$T_DAU")
ghi_so_do 06 chay_lai_toan_bo thoi_gian_tong "$TONG" s "" "$GD" "tu bat cum toi het"
echo "Xong sau ${TONG}s ($(python3 -c "print(round($TONG / 60, 1))") phút). Log: $LOG/"
[ "$TAT_CUM" = 1 ] && bash pipeline/infra/tat.sh > /dev/null 2>&1 && echo "Đã tắt cụm."
exit 0
