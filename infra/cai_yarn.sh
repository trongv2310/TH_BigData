#!/bin/bash
# Chép infra/yarn-site.xml vào Hadoop trong WSL, sao lưu bản cũ một lần (yarn-site.xml.truoc-do-an-co).
# Hoàn tác: cp ~/hadoop/etc/hadoop/yarn-site.xml.truoc-do-an-co ~/hadoop/etc/hadoop/yarn-site.xml rồi bật lại YARN.
source "$(dirname "${BASH_SOURCE[0]}")/moi_truong.sh"
DICH="$HADOOP_CONF_DIR/yarn-site.xml"
[ -f "$DICH.truoc-do-an-co" ] || cp "$DICH" "$DICH.truoc-do-an-co"
cp "$GOC_DO_AN/pipeline/infra/yarn-site.xml" "$DICH"
echo "Đã chép yarn-site.xml (bản cũ: $DICH.truoc-do-an-co). Cần bật lại YARN để có hiệu lực."
