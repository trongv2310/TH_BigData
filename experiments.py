"""Tên màn và đối chiếu thí nghiệm trích từ nhật ký dự án."""

STAGES = {
    "00": "Khảo sát và kế hoạch", "01": "Môi trường HDFS · YARN · Spark",
    "02": "Thu thập dữ liệu", "03": "Lưu trữ phân tán",
    "04": "Xử lý Spark batch", "05": "Phân tích và học máy",
    "06": "Streaming gần thực", "07": "Dashboard", "08": "Báo cáo và demo",
}

# Kết luận ngắn dùng để tìm tới tài liệu nguồn. Số đo đầy đủ nằm trong JSONL.
EVIDENCE = {
    "kiem_ke_du_lieu": ["Kiểm kê dữ liệu mẫu", "Đếm file, dung lượng và QA theo nguồn", "Dữ liệu ban đầu khoảng 180 MB", "177,7 MB trong 23 file", "Đạt"],
    "uoc_luong_kich_thuoc": ["Định dạng trên mẫu", "CSV, CSV gzip và Parquet với các kiểu nén", "Parquet nhỏ hơn CSV nhiều lần", "Parquet nhỏ hơn 3,0–3,3 lần. CSV gzip nhỏ hơn Parquet trên mẫu.", "Đạt một phần"],
    "uoc_luong_luoi": ["Chọn lưới từ mẫu", "0,05°, 0,1° và 0,25°", "Lưới 0,1° gom được nhiều điểm ảnh trong một ô", "2,0 điểm ảnh/ô. 27% ô chỉ có 1 điểm ảnh.", "Đạt"],
    "moi_truong": ["Tài nguyên môi trường", "Kiểm kê cùng các giai đoạn", "", "", ""],
    "bat_cum": ["Khởi động cụm", "HDFS và YARN", "Dưới 2 phút", "Khoảng 60 giây cho HDFS và YARN", "Đạt"],
    "ram_tien_trinh": ["RAM của cụm", "Heap mặc định và heap nhỏ", "HDFS và YARN dùng khoảng 2–3 GB", "Từ 3,4 GB xuống 2,3 GB sau khi giới hạn heap", "Đạt một phần"],
    "spark_pi": ["SparkPi và YARN", "Local, YARN với và không có Spark archive", "Local dưới 20 giây, YARN dưới 60 giây", "Local 11,5 giây. YARN 24–32 giây.", "Đạt"],
    "cat_s5p": ["Cắt dữ liệu Sentinel-5P", "Nguyên file, cắt khung và cắt khung + biến", "Cắt khung giảm ≥ 95%. Cắt thêm biến giảm 5–10 lần.", "Cắt khung giảm 99,9%. Cắt thêm biến giảm 4,8 lần.", "Đạt một phần"],
    "tai_s5p": ["Tải quỹ đạo", "Quỹ đạo CMR, tải theo tháng và tải lẻ", "≥ 98% quỹ đạo CMR có file", "1.045 / 1.050 quỹ đạo, bằng 99,5%", "Đạt"],
    "tong_ket_s5p": ["Kết quả thu thập Sentinel-5P", "Đếm toàn bộ quỹ đạo và điểm ảnh", "Khoảng 9,1 triệu điểm ảnh có CO", "7.987.247 điểm ảnh có CO", "Đạt một phần"],
    "tai_firms": ["Điểm cháy FIRMS", "VIIRS S-NPP, VIIRS NOAA-20 và MODIS", "Khoảng 241 nghìn điểm cháy, 30 MB", "241.457 điểm cháy, 18,5 MB", "Đạt"],
    "tai_open_meteo": ["Thu thập Open-Meteo", "Thời tiết và CO mô hình CAMS", "Đủ 137 điểm thời tiết trong toàn kỳ", "137 điểm, 2.403.528 dòng thời tiết", "Đạt"],
    "kiem_ke_raw": ["Kiểm kê đầy đủ dữ liệu thô", "Theo nguồn, tháng, ngày và ngưỡng QA", "", "", ""],
    "chuyen_doi": ["Chuyển NetCDF → Parquet", "Python một tiến trình, Spark local[4], Spark YARN", "Số dòng khớp. Spark nhanh hơn Python ít nhất 2 lần.", "Số dòng khớp. Spark YARN nhanh hơn 1,4 lần trên 2 năm.", "Đạt một phần"],
    "dinh_dang": ["Định dạng và nén", "CSV, Parquet, ORC với gzip, snappy và zstd", "Parquet truy vấn hai cột nhanh hơn CSV gzip ≥ 3 lần", "Parquet zstd nhanh hơn 10,7 lần ở q2. Dung lượng còn 0,19× CSV.", "Đạt"],
    "phan_vung": ["Phân vùng dữ liệu", "Theo ngày, theo tháng và không phân vùng", "Theo ngày lọc ngày nhanh nhất, quét toàn bộ chậm hơn 1,5–3 lần.", "Lọc ngày 0,22 giây, nhanh nhất. Quét toàn bộ chậm hơn theo tháng 4,3 lần.", "Đạt một phần"],
    "nhan_ban": ["Nhân bản HDFS", "Hệ số 1, 2 và 3", "Dung lượng tỷ lệ với số bản. Hệ số ≥ 2 đọc được khi tắt 1 DataNode.", "110,7 / 221,5 / 332,2 MB. Hệ số 1 không đọc được, hệ số 2 đọc được.", "Đạt"],
    "tong_ket_luu_tru": ["Dung lượng theo công đoạn", "Dữ liệu thô và Parquet zstd theo nguồn", "", "", ""],
    "tao_o_ngay": ["Lọc QA, gộp lưới và ghép nguồn", "QA > 0,5 và QA > 0,7", "Giữ khoảng 84% điểm ở QA > 0,5. Job dưới 5 phút.", "QA > 0,5 giữ 81,62%, bảo toàn số điểm khi gộp. Job chính 77,95 giây.", "Xem nhật ký"],
    "do_phan_giai_luoi": ["Độ phân giải trên 2 năm", "0,05°, 0,1° và 0,25°", "Lưới 0,1° giữ chi tiết và gom nhiều điểm ảnh", "1,98 điểm ảnh/ô, 25,9% ô chỉ có 1 điểm ảnh", "Xem nhật ký"],
    "shuffle_partitions": ["Shuffle partitions và AQE", "12, 48 và 200 partitions, có và không có AQE", "Khi tắt AQE, 12–48 partitions nhanh hơn 200 khoảng 20–50%.", "", ""],
    "so_executor": ["Số executor Spark", "YARN 1/2/3 executor và local[4]", "2 executor nhanh hơn 1 khoảng 1,5 lần.", "", ""],
    "co_theo_mua": ["Cột CO theo mùa", "Tháng 1–4 và tháng 6–10", "CO cao hơn vào mùa khô", "Cả nước 0,0430 và 0,0288 mol/m², tương ứng.", "Xem nhật ký"],
    "co_vung_thang": ["Cột CO theo tháng và vùng", "Cả nước và các vùng trọng tâm", "", "", ""],
    "do_phu": ["Độ phủ dữ liệu CO", "Ô đất liền Việt Nam có CO dùng được", "", "", ""],
    "ti_le_qa": ["Tỷ lệ QA theo tháng", "QA > 0,5 và QA > 0,7", "", "", ""],
    "phan_bo_qa": ["Phân bố QA", "Các mức QA trong dữ liệu", "", "", ""],
}

