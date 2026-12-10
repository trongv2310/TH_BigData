# Biến môi trường chung cho mọi script chạy trong WSL. Dùng: source pipeline/infra/moi_truong.sh
GOC_DO_AN="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export GOC_DO_AN
export HADOOP_HOME="$HOME/hadoop"
export HADOOP_CONF_DIR="$HADOOP_HOME/etc/hadoop"
export JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64      # Hadoop 3.3.6 đang chạy bằng Java 8 (hadoop-env.sh)
export JAVA17=/usr/lib/jvm/java-17-openjdk-amd64        # Kafka 4.x cần Java 17, chỉ dùng riêng cho Kafka
export KAFKA_HOME="${KAFKA_HOME:-$HOME/kafka}"
export PYSPARK_PYTHON=python3
export SPARK_HOME="$(python3 -c 'import pyspark, os; print(os.path.dirname(pyspark.__file__))')"
export PATH="$HADOOP_HOME/bin:$HADOOP_HOME/sbin:$HOME/.local/bin:$PATH"
HDFS_GOC=/co_vetinh
# mỗi lần chạy một script là một "lần chạy": các số đo lặp lại trong đó được gộp trung bình (xem ghi_so_do.gop)
export LAN_CHAY="${LAN_CHAY:-$(date +%Y%m%d-%H%M%S)-sh$$}"
SPARK_ARCHIVE="hdfs://localhost:9000$HDFS_GOC/he_thong/spark-jars-3.5.1.zip"

# ghi_so_do <giai_doan> <thi_nghiem> <chi_so> <gia_tri> <don_vi> [phuong_an] [nhan] [ghi_chu]
ghi_so_do() {
  [ "${GHI_SO_DO:-0}" = 1 ] || return 0
  python3 "$GOC_DO_AN/pipeline/tools/ghi_so_do.py" ghi --giai-doan "$1" --thi-nghiem "$2" --chi-so "$3" \
    --gia-tri "$4" --don-vi "$5" --phuong-an "${6:-}" --nhan "${7:-}" --ghi-chu "${8:-}" > /dev/null
}
bay_gio() { date +%s.%N; }
tru() { python3 -c "print(round($1 - $2, 2))"; }
