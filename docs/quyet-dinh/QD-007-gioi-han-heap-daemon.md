# QD-007: Giới hạn heap daemon Hadoop thay vì tăng RAM cho WSL

Ngày: 2026-12-10 · Giai đoạn: 01 · Trạng thái: chốt

## Chọn gì
`pipeline/infra/bat.sh` bật trực tiếp từng daemon với heap tối đa: NameNode 512 MB, SecondaryNameNode 256 MB, mỗi DataNode 256 MB,
ResourceManager 512 MB, NodeManager 384 MB. Không tạo `.wslconfig`.

## So với gì
| Phương án | WSL còn dùng được khi job YARN chạy | Ảnh hưởng |
|---|---|---|
| Heap mặc định (JVM tự lấy tới 1/4 RAM) | 986 MB | dưới ngưỡng 1 GB |
| `.wslconfig` tăng RAM WSL | chưa đo | Windows lúc đo chỉ còn trống 1,3–1,9 GB, tăng cho WSL thì Windows càng thiếu |
| Giới hạn heap daemon (chọn) | 2.590 MB | không đụng Windows; job nhỏ chậm hơn ~2,5 s (trong mức dao động) |

## Vì sao
Daemon Hadoop trên một cụm đồ án chỉ quản lý vài GB dữ liệu, không cần heap ~1,9 GB mỗi cái. Cắt heap trả lại ~1,6 GB cho Spark.

## Lệch đề xuất không
Không lệch slide. Lệch nhẹ cách làm có sẵn: HDFS không bật qua `~/start-4nodes.sh` nữa (script đó đi qua ssh nên biến môi trường không tới daemon);
`HEAP_NHO=0 bash pipeline/infra/bat.sh` quay về cách cũ.

## Khi nào xem lại
Nếu NameNode/DataNode báo hết heap (OutOfMemoryError trong `~/hadoop/logs`) khi số file trên HDFS tăng nhiều.
