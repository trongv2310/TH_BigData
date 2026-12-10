"""
GĐ03, phương án đối chứng A cho thí nghiệm `chuyen_doi`: chuyển file .nc bằng MỘT tiến trình Python (không Spark),
ghi Parquet cục bộ rồi `hdfs dfs -put` lên HDFS. Dùng cùng hàm đọc file với job Spark để so công bằng.

    python3 pipeline/jobs/chuyen_s5p_python.py --vao data/raw/s5p/2024-03 --ra /co_vetinh/thi_nghiem/chuyen_A --nhan 2024-03
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chuyen_s5p_parquet import doc_mot_file  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from ghi_so_do import ghi  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vao", required=True)
    ap.add_argument("--ra", required=True, help="thu muc tren HDFS")
    ap.add_argument("--nhan", default="")
    a = ap.parse_args()
    t0 = time.time()
    files = sorted(Path(a.vao).glob("*.nc"))
    df = pd.concat([doc_mot_file(f.name, f.read_bytes()) for f in files], ignore_index=True)
    t1 = time.time()
    tam = Path(tempfile.mkdtemp(prefix="chuyen_A_"))
    try:
        pq.write_to_dataset(pa.Table.from_pandas(df, preserve_index=False), tam, partition_cols=["date"],
                            compression="zstd")
        t2 = time.time()
        subprocess.run(["hdfs", "dfs", "-rm", "-r", "-f", "-skipTrash", a.ra], check=False, capture_output=True)
        subprocess.run(["hdfs", "dfs", "-mkdir", "-p", a.ra.rsplit("/", 1)[0]], check=True)
        subprocess.run(["hdfs", "dfs", "-put", str(tam), a.ra], check=True)
        t3 = time.time()
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    print(f"KET_QUA file={len(files)} dong={len(df)} doc={t1 - t0:.1f}s ghi={t2 - t1:.1f}s put={t3 - t2:.1f}s tong={t3 - t0:.1f}s")
    ghi("03", "chuyen_doi", "thoi_gian_chuyen", round(t3 - t0, 1), "s", phuong_an="A_python_1_tien_trinh", nhan=a.nhan,
        ghi_chu=f"doc+chuyen {t1 - t0:.1f}s, ghi parquet {t2 - t1:.1f}s, hdfs put {t3 - t2:.1f}s")
    ghi("03", "chuyen_doi", "so_dong", len(df), "dong", phuong_an="A_python_1_tien_trinh", nhan=a.nhan)
    ghi("03", "chuyen_doi", "so_file_vao", len(files), "file", phuong_an="A_python_1_tien_trinh", nhan=a.nhan)


if __name__ == "__main__":
    main()
