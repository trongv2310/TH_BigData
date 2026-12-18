"""Kiểm tra Chromium và chụp ảnh tại 1440×1000 và 390×844."""
import argparse
import os
from pathlib import Path
from statistics import median
from time import perf_counter

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
PAGES = {
    "tong-quan": ("Tổng quan", 'canvas[data-ready="true"]'),
    "ban-do": ("Bản đồ CO", 'canvas[data-ready="true"]'),
    "xu-huong": ("TP.HCM & xu hướng", "#co-trend svg"),
    "diem-chay": ("CO & điểm cháy", '#fire-map canvas[data-ready="true"]'),
    "phan-tich": ("Phân tích & ML", ".card"),
    "streaming": ("Gần thời gian thực", "#refresh-stream"),
    "streaming-that": ("Gần thời gian thực", "#refresh-stream"),
    "du-bao": ("Dự báo cột CO", "#forecast-body"),
    "he-thong": ("Hệ thống Big Data", "#metric-grid table"),
    "nhat-ky": ("Nhật ký", ".journal-body"),
}


def launch(playwright):
    cache = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "ms-playwright"
    installed = sorted(cache.glob("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe"))
    if installed:
        return playwright.chromium.launch(executable_path=str(installed[-1]))
    return playwright.chromium.launch(channel="msedge")


def check_page(page, route, title, marker):
    if route == "tong-quan":
        expect(page.locator("main .kpi")).to_have_count(6)
    expect(page.locator("main").get_by_role("heading", level=1, name=title, exact=True)).to_be_visible()
    page.locator(marker).first.wait_for()
    expect(page.locator("main .empty.error")).to_have_count(0)
    width, document_width = page.evaluate("[window.innerWidth,document.documentElement.scrollWidth]")
    assert document_width <= width + 1, (route, width, document_width)


def interactions(page, base):
    page.goto(base + "/#ban-do")
    expect(page.locator("canvas[data-ready=true]")).to_be_visible()
    expect(page.locator("#map-count")).to_contain_text("ô có CO")
    page.get_by_role("checkbox", name="Điểm cháy FIRMS").check()
    expect(page.locator("#fire-key")).to_contain_text("điểm cháy")
    page.get_by_role("button", name="Tháng", exact=True).click()
    expect(page.locator("#fire-key")).to_contain_text("gộp theo ô")
    canvas = page.locator("canvas")
    canvas.focus()
    canvas.press("ArrowRight")
    canvas.press("Enter")
    expect(page.locator("#cell-series svg")).to_be_visible()
    slider = page.get_by_role("slider")
    last = page.locator("#map-period").inner_text()
    slider.focus()
    slider.press("ArrowLeft")
    expect(page.locator("#map-period")).not_to_have_text(last)

    page.goto(base + "/#xu-huong")
    expect(page.locator("#co-trend svg")).to_be_visible()
    page.get_by_role("button", name="Ngày", exact=True).click()
    expect(page.locator("#wind-trend svg")).to_be_visible()
    expect(page.locator("#rain-trend svg")).to_be_visible()

    page.goto(base + "/#diem-chay")
    expect(page.locator("#fire-chart svg")).to_be_visible()
    expect(page.get_by_text("Tương quan chuỗi ngày · còn mùa vụ")).to_be_visible()
    expect(page.get_by_role("link", name="Kết luận chính GĐ05")).to_be_visible()
    page.locator("#fire-region").select_option("TP.HCM")
    page.get_by_role("button", name="2 ngày", exact=True).click()
    expect(page.get_by_role("button", name="2 ngày", exact=True)).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#fire-chart circle").first).to_be_attached()

    page.goto(base + "/#he-thong")
    expect(page.locator("#metric-grid table")).to_be_visible()
    expect(page.get_by_role("heading", name="Dòng chảy dữ liệu")).to_be_visible()
    page.get_by_role("button", name="Định dạng & nén", exact=True).click()
    expect(page.locator("#metric-grid table tbody tr")).to_have_count(7)
    expect(page.locator("#metric-filter")).to_have_attribute(
        "title", "Lọc QA > 0,5 rồi tính cột CO trung bình theo tháng.")
    expect(page.locator("#metric-grid abbr").filter(has_text="CSV + gzip")).to_have_attribute(
        "title", "Lưu CSV với bộ nén gzip.")
    expect(page.locator("#raw-grid table")).to_have_count(0)
    page.get_by_text("Biểu đồ so sánh", exact=True).click()
    expect(page.locator("#metric-chart .bar-row")).to_have_count(7)
    page.get_by_text("Xem từng lần đo", exact=True).click()
    expect(page.locator("#raw-grid table tbody tr")).to_have_count(15)
    page.get_by_role("searchbox").fill("Parquet + zstd")
    expect(page.locator("#metric-grid table tbody tr")).to_have_count(1)
    expect(page.locator("#raw-grid table tbody tr")).to_have_count(3)
    page.get_by_role("searchbox").fill("")
    page.locator("#stage-filter").select_option("02")
    expect(page.locator("#metric-grid table tbody tr")).to_have_count(8)
    page.get_by_role("button", name="Trang tổng hợp sau").click()
    expect(page.locator("#summary-pager")).to_contain_text(" · 2/")
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    assert page.evaluate("window.scrollY") > 0
    assert abs(page.locator("#sidebar").bounding_box()["y"]) <= 1
    for button, option, takeaway in [
        ("Phân vùng & AQE", "200 phân vùng · tắt AQE", "719,8 giây"),
        ("Số executor", "YARN · 2 executor", "56,9 giây"),
        ("Kafka & Spark", "Chu kỳ 30 giây", "14.941 bản ghi/giây"),
        ("Chạy lại pipeline", "Đưa NetCDF lên HDFS", "28,2 phút"),
    ]:
        page.get_by_role("button", name=button, exact=True).click()
        expect(page.locator("#metric-grid")).to_contain_text(option)
        page.get_by_text("Đối chiếu thí nghiệm", exact=True).click()
        expect(page.locator("#metric-context")).to_contain_text(takeaway)
    page.get_by_text("Xem hình thời gian theo bước", exact=True).click()
    image = page.get_by_role("img", name="Biểu đồ thời gian từng bước khi chạy lại pipeline")
    expect(image).to_be_visible()
    image.evaluate("(img) => img.decode()")

    page.goto(base + "/#nhat-ky?stage=04")
    expect(page.locator(".journal-body img").first).to_be_attached()
    expect(page.locator(".journal-body table").first).to_be_visible()
    image_button = page.get_by_role("button", name="Phóng to ảnh", exact=False).first
    expected_src = image_button.locator("img").get_attribute("src")
    image_button.click()
    lightbox = page.get_by_role("dialog", name="Ảnh nhật ký")
    expect(lightbox).to_be_visible()
    assert lightbox.locator("img").get_attribute("src").endswith(expected_src)
    page.keyboard.press("Escape")
    expect(lightbox).to_be_hidden()
    expect(image_button).to_be_focused()
    page.get_by_role("button", name="Quyết định", exact=True).click()
    expect(page.locator(".journal-body h1")).to_contain_text("QD-app-01")

    page.goto(base + "/#phan-tich")
    expect(page.locator("#cluster-map canvas[data-ready=true]")).to_be_visible()
    expect(page.get_by_text("1,49 lần vào mùa khô so với mùa mưa", exact=True)).to_be_visible()
    expect(page.get_by_text("GBT giảm RMSE 1,3%", exact=True)).to_be_visible()
    expect(page.get_by_text("Kết luận chính · r = 0,071", exact=True)).to_be_visible()
    expect(page.get_by_role("row").filter(has_text="Mốc khí hậu ô–tháng").get_by_text("0,500")).to_be_visible()
    expect(page.get_by_role("row").filter(has_text="GBT").get_by_text("0,00700")).to_be_visible()
    page.locator("#ml-region").select_option("Tây Bắc")
    page.locator("#ml-season").select_option("kho")
    expect(page.locator("#ml-correlation")).to_contain_text("0,219")
    page.get_by_role("button", name="TP.HCM", exact=True).click()
    expect(page.locator("#forecast-chart svg")).to_be_visible()
    page.locator("#p95-day").fill("2025-03-15")
    expect(page.locator("#p95-list")).to_contain_text("ô vượt ngưỡng")
    page.get_by_text("Xem các ô vượt cao nhất", exact=True).click()
    expect(page.locator("#p95-list table")).to_be_visible()

    stream_interactions(page, base)


def stream_interactions(page, base):
    state = {"state": {"status": "off"}, "metrics": [], "batches": [
        {"batch": 1, "thoi_diem": "2026-12-11T05:16:00+0700", "do_tre_tb_s": 7, "do_tre_p95_s": 12},
        {"batch": 2, "thoi_diem": "2026-12-11T05:16:10+0700", "do_tre_tb_s": 5, "do_tre_p95_s": 8},
        {"batch": 3, "thoi_diem": "2026-12-11T05:23:00+0700", "do_tre_tb_s": 6, "do_tre_p95_s": 10},
        {"batch": 4, "thoi_diem": "2026-12-11T05:23:10+0700", "do_tre_tb_s": 5, "do_tre_p95_s": 9},
    ], "alerts": [
        {"thoi_gian_canh_bao": "2026-12-11T05:23:00+0700", "gio_quet_utc": "2025-03-03T06:57:11",
         "tinh": "Đắk Nông", "co_tb": 0.04777, "nguong": 0.04777, "vuot_pct": 0},
        {"thoi_gian_canh_bao": "2026-12-11T05:23:00+0700", "gio_quet_utc": "2025-03-03T06:57:12",
         "tinh": "Kon Tum", "co_tb": 0.06, "nguong": 0.05, "vuot_pct": 20},
    ]}
    pattern = "**/api/analysis/stream"
    page.route(pattern, lambda route: route.fulfill(json=state))
    try:
        page.goto(base + "/#streaming?nguon=phat_lai")
        filter_toggle = page.get_by_role("checkbox", name="Chỉ hiện vượt ≥ 1%")
        expect(filter_toggle).to_be_checked()
        expect(page.locator("#stream-alerts tbody tr")).to_have_count(1)
        filter_toggle.uncheck()
        expect(page.get_by_text("< 0,1%", exact=True)).to_be_visible()
        expect(page.get_by_text("13:57:11 03/03/2025", exact=True)).to_be_visible()
        page.locator("#refresh-stream").click()
        expect(filter_toggle).not_to_be_checked()
        expect(page.locator("#stream-alerts tbody tr")).to_have_count(2)
        paths = page.locator("#stream-chart svg path[vector-effect]").evaluate_all(
            "(paths) => paths.map(path => path.getAttribute('d'))")
        assert len(paths) == 2 and all(path.count("M") == 2 for path in paths), paths
    finally:
        page.unroute(pattern)


def theme_interactions(browser, base):
    page = browser.new_page(color_scheme="light")
    try:
        page.goto(base)
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        assert page.evaluate("localStorage.length") == 0
        page.emulate_media(color_scheme="dark")
        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
        assert page.evaluate("localStorage.length") == 0
        page.locator("#theme").click()
        page.reload()
        expect(page.locator("html")).to_have_attribute("data-theme", "light")
        assert page.evaluate("localStorage.getItem('co-theme-choice')") == "light"
    finally:
        page.close()


def verify_live_stream(page):
    host = page.locator("#stream-body")
    expect(page.locator("#stream-status")).to_contain_text("Đang nhận lô phát lại", timeout=120000)
    current = [host.get_attribute("data-updated"), host.get_attribute("data-latest-alert")]
    page.wait_for_function(
        """previous => {
            const {updated, latestAlert} = document.querySelector('#stream-body').dataset;
            return updated && latestAlert && updated !== previous[0] && latestAlert !== previous[1];
        }""",
        arg=current, polling=250, timeout=120000,
    )
    expect(page.locator("#stream-alerts table")).to_be_visible()
    expect(page.locator("#stream-chart svg")).to_be_visible()
    expect(page.locator("#stream-cross-check")).to_contain_text("99,65%")
    expect(page.locator("#stream-alerts")).to_contain_text("Tỉnh / vùng")
    expect(host.locator(".kpi-value").nth(0)).not_to_have_text("—")
    expect(host.locator(".kpi-value").nth(1)).not_to_have_text("—")
    print(f"Streaming tự cập nhật lô {host.get_attribute('data-updated')} và cảnh báo {host.get_attribute('data-latest-alert')}.")


def run(base, selected_pages, live_stream=False, suffix="", output=None):
    output = Path(output) if output else ROOT / "docs" / "screenshots"
    output.mkdir(parents=True, exist_ok=True)
    screenshots = []
    load_times = []
    failures = []
    with sync_playwright() as p:
        browser = launch(p)
        if not live_stream:
            theme_interactions(browser, base)
        for size, viewport in (("desktop", {"width": 1440, "height": 1000}),
                               ("mobile", {"width": 390, "height": 844})):
            page = browser.new_page(viewport=viewport, device_scale_factor=1, is_mobile=size == "mobile",
                                    has_touch=size == "mobile")
            page.set_default_timeout(7000)
            page.on("pageerror", lambda error: failures.append(str(error)))
            page.on("response", lambda response: failures.append(f"{response.status} {response.url}")
                    if response.status >= 400 else None)
            for theme in ("dark", "light"):
                page.goto(base + "/#tong-quan", wait_until="domcontentloaded")
                if page.locator("html").get_attribute("data-theme") != theme:
                    page.locator("#theme").click()
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                if size == "mobile":
                    page.locator("#menu").click()
                    expect(page.locator("#menu")).to_have_attribute("aria-expanded", "true")
                    page.locator('#nav a[href="#ban-do"]').click()
                    expect(page.locator("#menu")).to_have_attribute("aria-expanded", "false")
                for route, (title, marker) in PAGES.items():
                    if route not in selected_pages:
                        continue
                    start = perf_counter()
                    if route == "tong-quan":
                        page.goto(base + "/#tong-quan", wait_until="domcontentloaded")
                        page.reload(wait_until="domcontentloaded")
                    else:
                        examples = {
                            "ban-do": "?fires=1",
                            "he-thong": "?stage=03&experiment=dinh_dang&metric=thoi_gian_q2",
                            "nhat-ky": "?stage=04",
                            "streaming": "?nguon=phat_lai",
                        }
                        destination = "streaming?nguon=that" if route == "streaming-that" else route + examples.get(route, "")
                        page.goto(base + "/#" + destination, wait_until="domcontentloaded")
                    check_page(page, route, title, marker)
                    if route == "phan-tich":
                        expect(page.locator("#cluster-map canvas[data-ready=true]")).to_be_visible()
                        p95_rows = page.locator("#p95-list details")
                        if p95_rows.count():
                            p95_rows.locator("summary").click()
                            page.evaluate("window.scrollTo(0, 0)")
                    if route == "streaming" and live_stream:
                        if size == "desktop" and theme == "dark":
                            verify_live_stream(page)
                        else:
                            expect(page.locator("#stream-status")).to_contain_text("Đang nhận lô phát lại")
                    if route == "streaming-that":
                        expect(page.locator(".page-head .segment button[aria-pressed=true]")).to_have_text("Dữ liệu thật")
                        if page.locator("#nrt-passes").count():
                            expect(page.locator('#nrt-map canvas[data-ready="true"]')).to_be_visible()
                            expect(page.locator("main .kpi-value").first).not_to_have_text("—")
                            page.evaluate("window.scrollTo(0, 0)")
                    if route == "du-bao" and page.locator("#forecast-map").count():
                        expect(page.locator('#forecast-map canvas[data-ready="true"]')).to_be_visible()
                        expect(page.locator("#du-bao-chart svg")).to_be_visible()
                        expect(page.locator("#forecast-skill svg")).to_be_visible()
                        buttons = page.locator(".page-head .segment button")
                        if buttons.count() > 1:          # nhiều tầm đạt tiêu chí: thử chuyển sang tầm cuối rồi về ngày mai
                            buttons.last.click()
                            expect(buttons.last).to_have_attribute("aria-pressed", "true")
                            page.get_by_role("button", name="Ngày mai", exact=True).click()
                        else:
                            expect(page.locator(".page-head")).to_contain_text("Ngày mai")
                        page.locator("#forecast-region").select_option("Hà Nội")
                        expect(page.locator("#du-bao-chart svg")).to_be_visible()
                        page.locator("#forecast-region").select_option("Cả nước")
                        expect(page.locator('#forecast-map canvas[data-ready="true"]')).to_be_visible()
                        page.evaluate("window.scrollTo(0, 0)")
                    if route == "ban-do":
                        expect(page.locator("#fire-key")).to_contain_text("điểm cháy")
                        page.locator("canvas").press("Enter")
                        expect(page.locator("#cell-series svg")).to_be_visible()
                        page.evaluate("window.scrollTo(0, 0)")
                    if route == "tong-quan" and size == "desktop":
                        load_times.append(perf_counter() - start)
                    if route == "nhat-ky":
                        page.locator(".journal-body img").evaluate_all(
                            "(images) => Promise.all(images.map(img => { img.loading = 'eager'; return img.decode(); }))")
                    lightbox_capture = bool(suffix) and route == "nhat-ky"
                    if lightbox_capture:
                        page.get_by_role("button", name="Phóng to ảnh", exact=False).first.click()
                        page.locator(".journal-lightbox img").evaluate("image => image.decode()")
                    if suffix and not live_stream and route == "streaming" and size == "mobile" and theme == "light":
                        page.get_by_role("checkbox", name="Chỉ hiện vượt ≥ 1%").uncheck()
                        page.evaluate("window.scrollTo(0, 0)")
                    path = output / f"app-{route}-{theme}-{size}{suffix}.png"
                    page.screenshot(path=path, full_page=not lightbox_capture, animations="disabled")
                    if lightbox_capture:
                        page.keyboard.press("Escape")
                    screenshots.append(path)
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
            if size == "desktop" and not set(selected_pages) <= {"streaming", "streaming-that", "du-bao"}:
                interactions(page, base)
            page.close()
        browser.close()
    assert not failures, failures
    print(f"{len(screenshots)} ảnh.")
    if load_times:
        print(f"Tổng quan desktop tới lúc hiện bản đồ: trung vị {median(load_times):.2f} giây, {len(load_times)} lần.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    parser.add_argument("--pages", nargs="+", choices=PAGES, default=list(PAGES))
    parser.add_argument("--live-stream", action="store_true", help="Kiểm tra cảnh báo tự cập nhật khi demo đang phát lại.")
    parser.add_argument("--qa", action="store_true", help="Ghi ảnh kiểm tra QA riêng với hậu tố -qa.")
    parser.add_argument("--ra", help="Thư mục ghi ảnh (mặc định docs/screenshots).")
    options = parser.parse_args()
    run(options.url.rstrip("/"), options.pages, options.live_stream, "-qa" if options.qa else "", options.ra)
