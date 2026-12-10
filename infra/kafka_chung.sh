# Hàm dùng chung cho script streaming. Dùng: source pipeline/infra/kafka_chung.sh
source "$(dirname "${BASH_SOURCE[0]}")/moi_truong.sh"
kafka_lenh() { JAVA_HOME=$JAVA17 PATH=$JAVA17/bin:$PATH "$KAFKA_HOME/bin/$1" "${@:2}"; }
tao_topic() {   # tao_topic <tên> <số partition>
  kafka_lenh kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic "$1" \
    --partitions "$2" --replication-factor 1 > /dev/null 2>&1
}
cho_dong() {    # cho_dong <file log> <chuỗi> <giây tối đa>
  for _ in $(seq 1 "$3"); do grep -q "$2" "$1" 2>/dev/null && return 0; sleep 1; done; return 1
}
