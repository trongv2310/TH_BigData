#!/bin/bash
# Chạy lại dự báo sau mỗi lượt bay thật mới (demo_stream.sh bat_that bật vòng này, tat thì dừng).
# Mỗi 5 phút gọi chay_nrt.py --neu-co-luot-moi bằng Python Windows có scikit-learn (biến PY_DU_BAO), log /tmp/co_vetinh_du_bao.log.
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
while true; do
  "$PY_DU_BAO" pipeline/du_bao/chay_nrt.py --neu-co-luot-moi 2>&1 | grep -v -i warn
  sleep "${CHU_KY_DU_BAO:-300}"
done
