#!/bin/bash
# GĐ03, thí nghiệm nhan_ban: tắt một DataNode đang giữ block của bảng replication 1, thử đọc bảng r1 và r2, rồi bật lại.
# Cần có sẵn /co_vetinh/thi_nghiem/nhan_ban/r1 và r2 (do jobs/thi_nghiem_luu_tru.py --loai nhan_ban tạo).
source "$(dirname "${BASH_SOURCE[0]}")/moi_truong.sh"
R1=/co_vetinh/thi_nghiem/nhan_ban/r1; R2=/co_vetinh/thi_nghiem/nhan_ban/r2
cong=$(hdfs fsck $R1 -files -blocks -locations 2>/dev/null | grep -o '127.0.0.1:98[0-9]6' | head -1 | cut -d: -f2)
case "$cong" in 9866) id=trong ;; 9876) id=dn2 ;; 9886) id=dn3 ;; 9896) id=dn4 ;; *) echo "!! khong tim thay DataNode giu block ($cong)"; exit 1 ;; esac
echo "Tat DataNode $id (cong $cong), dang giu block cua $R1"
pkill -f "hadoop.id.str=$id " ; sleep 5
doc() { timeout 120 hdfs dfs -cat "$1/*.parquet" > /dev/null 2>/tmp/co_vetinh_doc.err && echo 1 || echo 0; }
k1=$(doc $R1); k2=$(doc $R2)
echo "Doc $R1 (1 ban sao): $([ $k1 = 1 ] && echo DUOC || echo KHONG DUOC: $(grep -o 'BlockMissingException\|Could not obtain block' /tmp/co_vetinh_doc.err | head -1))"
echo "Doc $R2 (2 ban sao): $([ $k2 = 1 ] && echo DUOC || echo KHONG DUOC)"
ghi_so_do 03 nhan_ban doc_duoc_khi_tat_1_datanode "$k1" "1=duoc" r1 "" "tat DataNode $id"
ghi_so_do 03 nhan_ban doc_duoc_khi_tat_1_datanode "$k2" "1=duoc" r2 "" "tat DataNode $id"
echo "Bat lai DataNode $id"
if [ "$id" = trong ]; then
  HDFS_DATANODE_OPTS="-Xmx256m" setsid nohup hdfs --daemon start datanode > /dev/null 2>&1 < /dev/null
else
  i=${id#dn}; c=$((i + 5))
  HDFS_DATANODE_OPTS="-Xmx256m" setsid nohup env HADOOP_IDENT_STRING=$id hdfs datanode -D dfs.datanode.data.dir=file://$HOME/hadoop_data/hdfs/datanode$i \
    -D dfs.datanode.address=0.0.0.0:98${c}6 -D dfs.datanode.http.address=0.0.0.0:98${c}4 -D dfs.datanode.ipc.address=0.0.0.0:98${c}7 > /dev/null 2>&1 < /dev/null &
fi
for _ in $(seq 1 30); do [ "$(hdfs dfsadmin -report 2>/dev/null | grep -o 'Live datanodes ([0-9]*)' | grep -o '[0-9]*')" = 4 ] && break; sleep 2; done
hdfs dfsadmin -report 2>/dev/null | grep 'Live datanodes'
echo "Doc lai $R1 sau khi bat: $([ $(doc $R1) = 1 ] && echo DUOC || echo KHONG DUOC)"
