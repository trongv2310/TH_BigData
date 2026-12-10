#!/bin/bash
# In tình trạng cụm và RAM từng tiến trình Java. GHI_SO_DO=1 NHAN=<lúc đo> để ghi RAM vào metrics.
source "$(dirname "${BASH_SOURCE[0]}")/moi_truong.sh"
GD="${GIAI_DOAN:-01}"; LUC="${NHAN:-}"
vai_tro() {
  case "$1" in
    *server.namenode.NameNode*) echo namenode ;;
    *SecondaryNameNode*) echo secondary_namenode ;;
    *datanode.DataNode*) d=$(echo "$1" | grep -o 'hadoop.id.str=[a-z0-9]*' | cut -d= -f2); echo "datanode_${d:-dn}" ;;
    *ResourceManager*) echo resourcemanager ;;
    *NodeManager*) echo nodemanager ;;
    *kafka.Kafka*) echo kafka ;;
    *SparkSubmit*) echo spark_driver ;;
    *ExecutorLauncher*|*ApplicationMaster*) echo yarn_am ;;
    *CoarseGrainedExecutorBackend*) echo spark_executor ;;
    *airflow*) echo airflow ;;
    *) echo khac ;;
  esac
}
echo "== Tiến trình Java (RSS MB)"
tong=0; declare -A dem
while read -r pid rss cmd; do
  v=$(vai_tro "$cmd"); mb=$((rss / 1024)); tong=$((tong + mb))
  dem[$v]=$(( ${dem[$v]:-0} + 1 )); [ "${dem[$v]}" -gt 1 ] && v="${v}_${dem[$v]}"
  printf "  %-22s %6s MB  (pid %s)\n" "$v" "$mb" "$pid"
  ghi_so_do "$GD" ram_tien_trinh ram_rss "$mb" MB "$LUC" "$v"
done < <(ps -eo pid=,rss=,args= | grep "[j]ava" | grep -v -E "^ *[0-9]+ +[0-9]+ +(/bin/)?bash ")   # bỏ vỏ bash của container YARN
echo "  tổng Java: $tong MB"
ghi_so_do "$GD" ram_tien_trinh ram_rss_tong_java "$tong" MB "$LUC" ""
read -r _ tot dung _ _ _ con < <(free -m | grep Mem:)
echo "== WSL RAM: tổng $tot MB, dùng $dung MB, còn dùng được $con MB"
ghi_so_do "$GD" ram_tien_trinh ram_wsl_dung "$dung" MB "$LUC" ""
ghi_so_do "$GD" ram_tien_trinh ram_wsl_con_dung_duoc "$con" MB "$LUC" ""
if pgrep -f 'server.namenode.NameNode' > /dev/null; then
  echo "== HDFS"; hdfs dfsadmin -report 2>/dev/null | grep -E 'Live datanodes|DFS Used:|DFS Remaining:' | head -3
fi
if pgrep -f 'resourcemanager.ResourceManager' > /dev/null; then
  echo "== YARN"; yarn node -list 2>/dev/null | tail -n +2
fi
