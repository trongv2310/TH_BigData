#!/bin/bash
# Tắt cụm theo thứ tự ngược: Kafka -> YARN -> HDFS. Không xoá dữ liệu.
source "$(dirname "${BASH_SOURCE[0]}")/moi_truong.sh"
if pgrep -f '[k]afka.Kafka' > /dev/null; then
  echo "== Kafka"; JAVA_HOME=$JAVA17 PATH=$JAVA17/bin:$PATH "$KAFKA_HOME/bin/kafka-server-stop.sh"; sleep 3
fi
echo "== YARN"
yarn --daemon stop nodemanager 2>/dev/null
yarn --daemon stop resourcemanager 2>/dev/null
echo "== HDFS"
bash "$HOME/stop-4nodes.sh" 2>/dev/null
sleep 2
pgrep -af 'java' | grep -E 'NameNode|DataNode|ResourceManager|NodeManager|kafka' | cut -c1-90 || echo "Đã tắt hết."
