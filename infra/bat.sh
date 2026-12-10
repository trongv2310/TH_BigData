#!/bin/bash
# Bật cụm theo thứ tự: HDFS (NameNode + 4 DataNode) -> YARN (RM + NM) -> Kafka (chỉ khi KAFKA=1).
# Mỗi bước chờ tới khi dịch vụ thật sự dùng được rồi mới sang bước sau.
#   bash pipeline/infra/bat.sh                 # HDFS + YARN
#   KAFKA=1 bash pipeline/infra/bat.sh         # thêm Kafka
#   GHI_SO_DO=1 bash pipeline/infra/bat.sh     # ghi thời gian bật vào metrics (giai đoạn 01)
source "$(dirname "${BASH_SOURCE[0]}")/moi_truong.sh"
GD="${GIAI_DOAN:-01}"
CHE_DO_HEAP=$([ "${HEAP_NHO:-1}" = 1 ] && echo heap_nho || echo heap_mac_dinh)

echo "== 1. HDFS"
t0=$(bay_gio)
if pgrep -f 'server.namenode.NameNode' > /dev/null; then
  echo "NameNode đã chạy"; DA_CHAY_HDFS=1
else
  if [ "${HEAP_NHO:-1}" = 1 ]; then
    # Bật trực tiếp từng daemon (giống ~/start-4nodes.sh nhưng không qua ssh) để biến *_OPTS giới hạn heap có tác dụng.
    # Mặc định JVM cho mỗi daemon dùng tới 1/4 RAM; 9 tiến trình Java trên WSL ~7,6 GB thì quá nhiều (đo ở GĐ01).
    export HDFS_NAMENODE_OPTS="-Xmx512m" HDFS_SECONDARYNAMENODE_OPTS="-Xmx256m" HDFS_DATANODE_OPTS="-Xmx256m"
    sudo service ssh start > /dev/null 2>&1   # stop-dfs.sh trong tat.sh vẫn dùng ssh
    for d in namenode secondarynamenode datanode; do
      setsid nohup hdfs --daemon start $d > /tmp/co_vetinh_hdfs_start.log 2>&1 < /dev/null
    done
    for i in 2 3 4; do   # DataNode 2-4: cùng thư mục và cổng với ~/start-4nodes.sh (dn2 987x, dn3 988x, dn4 989x)
      c=$((i + 5))
      setsid nohup env HADOOP_IDENT_STRING=dn$i hdfs datanode         -D dfs.datanode.data.dir=file://$HOME/hadoop_data/hdfs/datanode$i         -D dfs.datanode.address=0.0.0.0:98${c}6 -D dfs.datanode.http.address=0.0.0.0:98${c}4         -D dfs.datanode.ipc.address=0.0.0.0:98${c}7 > /dev/null 2>&1 < /dev/null &
    done
  else
    bash "$HOME/start-4nodes.sh" > /tmp/co_vetinh_hdfs_start.log 2>&1 || true
  fi
fi
if ! timeout 180 hdfs dfsadmin -safemode wait > /dev/null 2>&1; then
  echo "!! HDFS chưa ra khỏi safe mode sau 180 giây, xem /tmp/co_vetinh_hdfs_start.log"; exit 1
fi
for _ in $(seq 1 30); do
  so_dn=$(hdfs dfsadmin -report 2>/dev/null | grep -o 'Live datanodes ([0-9]*)' | grep -o '[0-9]*')
  [ "${so_dn:-0}" -ge 4 ] && break; sleep 2
done
t1=$(bay_gio)
echo "DataNode sống: ${so_dn:-0}; $(tru $t1 $t0) giây"
[ -z "$DA_CHAY_HDFS" ] && ghi_so_do "$GD" bat_cum thoi_gian_bat "$(tru $t1 $t0)" s "$CHE_DO_HEAP" hdfs "NameNode + 4 DataNode, toi khi het safe mode va du 4 DN"
[ "${so_dn:-0}" -ge 4 ] || { echo "!! chưa đủ 4 DataNode"; exit 1; }

echo "== 2. YARN"
t0=$(bay_gio)
if pgrep -f 'resourcemanager.ResourceManager' > /dev/null; then
  echo "ResourceManager đã chạy"; DA_CHAY_YARN=1
else
  # setsid + nohup: tách khỏi phiên wsl.exe; nếu không, YARN bị tắt ngay khi lệnh wsl.exe kết thúc (đã gặp 10/12/2026)
  [ "${HEAP_NHO:-1}" = 1 ] && export YARN_RESOURCEMANAGER_OPTS="-Xmx512m" YARN_NODEMANAGER_OPTS="-Xmx384m"
  setsid nohup yarn --daemon start resourcemanager > /dev/null 2>&1 < /dev/null &
  sleep 3
  setsid nohup yarn --daemon start nodemanager > /dev/null 2>&1 < /dev/null &
fi
for _ in $(seq 1 60); do
  yarn node -list 2>/dev/null | grep -q RUNNING && break; sleep 2
done
t1=$(bay_gio)
yarn node -list 2>/dev/null | grep -q RUNNING || { echo "!! NodeManager chưa đăng ký với ResourceManager"; exit 1; }
echo "NodeManager RUNNING; $(tru $t1 $t0) giây"
[ -z "$DA_CHAY_YARN" ] && ghi_so_do "$GD" bat_cum thoi_gian_bat "$(tru $t1 $t0)" s "$CHE_DO_HEAP" yarn "RM + NM, toi khi NM RUNNING"

if [ "${KAFKA:-0}" = 1 ]; then
  echo "== 3. Kafka"
  t0=$(bay_gio)
  if pgrep -f '[k]afka.Kafka' > /dev/null; then
    echo "Kafka đã chạy"; DA_CHAY_KAFKA=1
  else
    KAFKA_HEAP_OPTS="-Xmx512m -Xms256m" JAVA_HOME=$JAVA17 PATH=$JAVA17/bin:$PATH setsid nohup "$KAFKA_HOME/bin/kafka-server-start.sh" -daemon       "$KAFKA_HOME/config/server.properties" > /dev/null 2>&1 < /dev/null &
  fi
  for _ in $(seq 1 30); do
    JAVA_HOME=$JAVA17 PATH=$JAVA17/bin:$PATH "$KAFKA_HOME/bin/kafka-topics.sh" --bootstrap-server localhost:9092 --list > /dev/null 2>&1 && break
    sleep 2
  done
  t1=$(bay_gio)
  echo "Kafka trả lời; $(tru $t1 $t0) giây"
  [ -z "$DA_CHAY_KAFKA" ] && ghi_so_do "$GD" bat_cum thoi_gian_bat "$(tru $t1 $t0)" s "$CHE_DO_HEAP" kafka "broker KRaft tra loi lenh list topic"
fi
echo "Xong. NameNode UI http://localhost:9870  ·  YARN UI http://localhost:8088"
