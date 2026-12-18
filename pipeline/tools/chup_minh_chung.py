"""
GĐ08: chụp ảnh minh chứng các giao diện web khi cụm đang chạy (HDFS, YARN, Spark UI của luồng, dashboard).
Cần: cụm đã bật (`bat.sh`), demo streaming đang chạy (`demo_stream.sh bat` hoặc `bat_that`), app đang chạy (`app/chay.ps1`).

    python pipeline/tools/chup_minh_chung.py --app-id application_1797483558259_0001

Ảnh ghi vào docs/hinh/minh-chung/, chủ đề sáng (để in), khung 1600 × 1000.
"""
import argparse
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

GOC = Path(__file__).resolve().parents[2]
RA = GOC / "docs" / "hinh" / "minh-chung"


def mo_trinh_duyet(pw):
    cache = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "ms-playwright"
    co_san = sorted(cache.glob("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe"))
    if co_san:
        return pw.chromium.launch(executable_path=str(co_san[-1]))
    return pw.chromium.launch(channel="msedge")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app-id", required=True, help="application_id của consumer streaming trên YARN")
    ap.add_argument("--chi", nargs="*", help="chỉ chụp các ảnh có tên này")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    RA.mkdir(parents=True, exist_ok=True)
    spark = f"http://localhost:8088/proxy/{a.app_id}"
    # (tên file, url, chờ selector, cuộn tới selector hoặc None, cao trang)
    anh = [
        ("hdfs-tong-quan", "http://localhost:9870/dfshealth.html#tab-overview", "#tab-overview table", None, 1000),
        ("hdfs-datanode", "http://localhost:9870/dfshealth.html#tab-datanode", "#table-datanodes tbody tr", None, 900),
        ("hdfs-co-vetinh", "http://localhost:9870/explorer.html#/co_vetinh", "#table-explorer tbody tr", None, 900),
        ("hdfs-s5p-co", "http://localhost:9870/explorer.html#/co_vetinh/s5p_co", "#table-explorer tbody tr", None, 900),
        ("yarn-ung-dung", "http://localhost:8088/cluster/apps", "#apps tbody tr", None, 900),
        ("yarn-node", "http://localhost:8088/cluster/nodes", "#nodes tbody tr", None, 700),
        ("spark-streaming", f"{spark}/StreamingQuery/", "table", None, 900),
        ("spark-streaming-chi-tiet", f"{spark}/StreamingQuery/", "table", None, 1400),
        ("spark-jobs", f"{spark}/jobs/", "#completedJob-table, table", None, 1000),
        ("spark-executors", f"{spark}/executors/", "#active-executors-table tbody tr", None, 900),
        ("app-streaming", "http://127.0.0.1:8765/#streaming?nguon=phat_lai", "#refresh-stream", None, 1300),
        ("app-du-lieu-that", "http://127.0.0.1:8765/#streaming?nguon=that", '#nrt-map canvas[data-ready="true"]', None, 1300),
        ("app-du-bao", "http://127.0.0.1:8765/#du-bao", '#forecast-map canvas[data-ready="true"]', None, 1100),
        ("app-tong-quan", "http://127.0.0.1:8765/#tong-quan", 'canvas[data-ready="true"]', None, 1100),
        ("app-ban-do", "http://127.0.0.1:8765/#ban-do", 'canvas[data-ready="true"]', None, 1100),
        ("app-phan-tich", "http://127.0.0.1:8765/#phan-tich", ".card", None, 1300),
        ("app-he-thong", "http://127.0.0.1:8765/#he-thong", "#metric-grid table", None, 1100),
    ]
    with sync_playwright() as pw:
        b = mo_trinh_duyet(pw)
        for ten, url, cho, _, cao in anh:
            if a.chi and ten not in a.chi:
                continue
            ctx = b.new_context(viewport={"width": 1600, "height": cao}, color_scheme="light", locale="vi-VN")
            p = ctx.new_page()
            try:
                p.goto(url, wait_until="networkidle", timeout=60_000)
                p.locator(cho).first.wait_for(timeout=30_000)
                if ten == "spark-streaming-chi-tiet":   # mở truy vấn đang chạy để thấy biểu đồ tốc độ, độ trễ
                    link = p.locator("a[href*='StreamingQuery/statistics']").first
                    link.click()
                    p.wait_for_load_state("networkidle")
                    p.wait_for_timeout(2500)
                p.wait_for_timeout(1500)
                p.screenshot(path=str(RA / f"{ten}.png"))
                print(f"ok   {ten}")
            except Exception as e:  # noqa: BLE001
                print(f"LOI  {ten}: {str(e).splitlines()[0][:150]}")
            ctx.close()
        b.close()


if __name__ == "__main__":
    main()
