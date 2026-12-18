"""Kiểm tra API bằng dữ liệu dự án và mẫu nhỏ tách biệt cho hợp đồng đang chờ."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from starlette.testclient import TestClient

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
from main import create_app  # noqa: E402
from sources import Sources  # noqa: E402
from tro_ly import SYSTEM_PROMPT, Assistant, build_prompt  # noqa: E402

FAKE = '"{python}" "' + str(APP / "tests" / "claude_gia.py") + '"'


class ProjectApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Sources(APP.parent)
        cls.client = TestClient(create_app(cls.source))

    def test_home_and_invalid_calendar(self):
        self.assertIn("Cột CO Việt Nam", self.client.get("/").text)
        self.assertEqual(self.client.get("/api/map/slice?period=2025-02-29").status_code, 422)
        self.assertEqual(self.client.get("/api/map/cell/152/0").status_code, 422)

    def test_static_files_are_revalidated(self):
        for path in ("/", "/assets/app.js", "/assets/forecast.js"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["cache-control"], "no-cache")

    def test_paged_and_filtered_metrics(self):
        catalog = self.client.get("/api/metrics/catalog").json()
        if not catalog["count"]:
            self.skipTest("Cần tệp số đo của đồ án.")
        path = "/api/metrics/rows?stage=03&experiment=dinh_dang&metric=thoi_gian_q2&size=3"
        start = self.client.get(path).json()
        next_page = self.client.get(path + "&page=2").json()
        self.assertGreater(start["total"], 3)
        self.assertEqual(len(start["rows"]), 3)
        self.assertTrue(all(row["chi_so"] == "thoi_gian_q2" for row in start["rows"]))
        self.assertNotEqual(start["rows"], next_page["rows"])
        self.assertTrue(start["chart"])
        self.assertEqual(self.client.get("/api/metrics/rows?size=201").status_code, 422)

    def test_metric_summary_and_flow(self):
        catalog = self.client.get("/api/metrics/catalog").json()
        if not catalog["count"]:
            self.skipTest("Cần tệp số đo của đồ án.")
        self.assertEqual(catalog["metric_terms"]["thoi_gian_q2"][0], "Thời gian truy vấn Q2")
        self.assertEqual(catalog["option_terms"]["csv_gzip"][0], "CSV + gzip")
        self.assertEqual(catalog["flow"][0]["volume"]["source"], "metrics/so_do.jsonl")
        params = {"stage": "03", "experiment": "dinh_dang", "metric": "thoi_gian_q2", "search": "CSV + gzip"}
        aggregated = self.client.get("/api/metrics/rows", params={**params, "view": "summary"}).json()
        raw = self.client.get("/api/metrics/rows", params=params).json()["rows"]
        self.assertEqual(aggregated["total"], 1)
        row = aggregated["rows"][0]
        values = [entry["gia_tri"] for entry in raw]
        self.assertEqual(row["count"], len(values))
        self.assertAlmostEqual(row["mean"], sum(values) / len(values))
        self.assertEqual((row["minimum"], row["maximum"]), (min(values), max(values)))

    def test_real_day_month_and_cell(self):
        catalog = self.client.get("/api/map/catalog").json()
        if not catalog["has_cells"] or not catalog["has_fires"]:
            self.skipTest("Cần các bảng không gian đã xuất.")
        day = catalog["days"][-1]
        daily = self.client.get("/api/map/slice", params={"period": day, "fires": "true"}).json()
        monthly = self.client.get("/api/map/slice", params={"period": day[:7], "fires": "true"}).json()
        self.assertGreater(daily["fire_count"], 0)
        self.assertEqual(daily["fire_count"], len(daily["fires"]))
        self.assertGreater(monthly["fire_count"], daily["fire_count"])
        self.assertEqual(monthly["fire_count"], sum(row[2] for row in monthly["fires"]))
        iy, ix, co, _ = daily["cells"][0]
        timeline = self.client.get(f"/api/map/cell/{iy}/{ix}").json()["rows"]
        self.assertEqual(dict(timeline)[day], co)

    def test_trends_and_lag(self):
        trends = self.client.get("/api/trends").json()
        if not trends["daily"]:
            self.skipTest("Cần bảng chuỗi theo ngày đã xuất.")
        self.assertEqual({row["region"] for row in trends["monthly"]}, {"Cả nước", "TP.HCM"})
        self.assertTrue(any(row["wind"] is not None and row["rain"] is not None for row in trends["daily"]))
        preview = self.client.get("/api/analysis/fire").json()["preview"]["Cả nước"]
        self.assertEqual(set(preview), {"0", "1", "2"})
        self.assertGreater(len(preview["2"]["points"]), 700)
        self.assertTrue(-1 <= preview["2"]["r"] <= 1)

    def test_real_ml_exports(self):
        data = self.client.get("/api/analysis/ml").json()
        if not data["correlations"] or not data["threshold_available"]:
            self.skipTest("Cần bảng xuất GĐ05.")
        self.assertEqual(len(data["correlations"]), 45)
        self.assertEqual({row[2] for row in data["cluster_cells"]}, {0, 1})
        models = {row["mo_hinh"]: row["rmse"] for row in data["models"]}
        improvement = 100 * (1 - models["gbt"] / models["khi_hau_o_thang"])
        self.assertAlmostEqual(improvement, 1.3, places=1)
        results = self.client.get("/api/analysis/ml/anomalies", params={"day": data["latest"]}).json()
        self.assertTrue(results["available"])
        self.assertTrue(all(row["co_tb"] > row["nguong"] for row in results["rows"]))

    def test_real_forecast(self):
        data = self.client.get("/api/forecast").json()
        if not data["available"] or not data["evaluated"]:
            self.skipTest("Cần mô hình GĐ10 và một lần chạy dự báo thật.")
        horizons = data["choice"]["horizons"]
        self.assertEqual(horizons, list(range(1, data["choice"]["N"] + 1)))
        self.assertEqual([item["h"] for item in data["run"]["horizons"]], horizons)
        self.assertEqual([test["h"] for test in data["tests"]], horizons)
        self.assertEqual([row["h"] for row in data["choice"]["by_h"]], list(range(1, 8)))
        for item in data["run"]["horizons"]:
            slice_ = self.client.get("/api/forecast/map", params={"h": item["h"]}).json()
            self.assertEqual(slice_["day"], item["ngay_dich"])
            self.assertEqual(len(slice_["cells"]), item["so_o_du_bao"])
            self.assertEqual(len(slice_["marks"]), item["so_o_vuot_p95"])

    def test_status_table_marks_finished_stages(self):
        overview = self.client.get("/api/overview").json()
        if not overview["kpi"]["replay_delay"]:
            self.skipTest("Cần số đo và tiến độ GĐ06.")
        stages = {row["id"]: row["state"] for row in overview["stages"]}
        self.assertEqual((stages["05"], stages["06"]), ("done", "done"))

    def test_journal_and_media(self):
        index = self.client.get("/api/journal").json()
        if not index:
            self.skipTest("Cần các nhật ký của đồ án.")
        journal = self.client.get("/api/journal/nhat-ky/04-xu-ly-batch.md")
        self.assertIn("(a) Trước khi làm", journal.json()["markdown"])
        self.assertEqual(self.client.get("/media/hinh/04-co-vung-thang.png").status_code, 200)
        self.assertEqual(self.client.get("/api/journal/nhat-ky/_MAU.md").status_code, 404)
        self.assertEqual(self.client.get("/media/hinh/AGENTS.md").status_code, 404)


class ExportApi(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        self.client = TestClient(create_app(Sources(self.root, data=self.data)))

    def test_missing_exports_have_empty_state(self):
        self.assertFalse(self.client.get("/api/map/catalog").json()["has_cells"])
        self.assertFalse(self.client.get("/api/analysis/ml").json()["threshold_available"])
        self.assertEqual(self.client.get("/api/analysis/stream").json()["alerts"], [])

    def test_stream_reads_replay_metrics_and_partial_append(self):
        stream = self.data / "stream"
        stream.mkdir()
        now = datetime.now(timezone.utc).isoformat()
        (stream / "so_do_stream.jsonl").write_text(
            json.dumps({"thoi_diem": now, "phuong_an": "demo", "giay_xu_ly": 10, "so_ban_ghi": 45,
                        "do_tre_tb_s": 4, "do_tre_p95_s": 6}) + "\n", encoding="utf-8")
        (stream / "canh_bao.jsonl").write_text(
            '{"co_tb":0.08,"trong_vn":false}\n{"co_tb":0.09}\n'
            '{"co_tb":0.05,"trong_vn":true,"tinh":"Đắk Nông"}\n'
            '{"co_tb":0.07,"trong_vn":true,"thoi_gian_canh_bao":"2999-01-01T00:00:00+00:00"}\n{"co_tb"', encoding="utf-8")
        (stream / "cu").mkdir()
        (stream / "cu" / "canh_bao_truoc_mat_na_vn.jsonl").write_text(
            '{"co_tb":0.99,"trong_vn":true}\n', encoding="utf-8")
        (stream / "kiem_cheo_ngay.json").write_text(
            '[{"chung":1708,"canh_bao_batch":1708,"canh_bao_stream":1714},'
            '{"chung":1,"canh_bao_batch":1,"canh_bao_stream":1}]', encoding="utf-8")
        data = self.client.get("/api/analysis/stream").json()
        self.assertEqual(data["state"]["status"], "replay")
        self.assertEqual(data["state"]["rows_per_second"], 4.5)
        self.assertEqual(data["state"]["p95_seconds"], 6)
        self.assertEqual(data["alerts"], [{"co_tb": 0.05, "trong_vn": True, "tinh": "Đắk Nông"}])
        self.assertEqual(data["cross_check"]["batch_match_pct"], 100)
        self.assertEqual(round(data["cross_check"]["stream_match_pct"], 2), 99.65)

    def test_threshold_is_calendar_month_and_not_rounded_before_comparison(self):
        pq.write_table(pa.table({"ngay": ["2025-12-31", "2025-12-31"], "o_lat": [1, 2],
                                 "o_lon": [2, 2], "co_tb": [0.04000004, 0.04]}), self.data / "o_ngay.parquet")
        pq.write_table(pa.table({"o_lat": [1, 1, 2], "o_lon": [2, 2, 2], "thang_trong_nam": [12, 11, 12],
                                 "nguong": [0.04, 0.06, 0.04]}), self.data / "nguong_p95.parquet")
        data = self.client.get("/api/analysis/ml/anomalies?day=2025-12-31").json()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["rows"][0]["o_lat"], 1)

    def test_real_pass_merges_split_batches_and_keeps_replay_apart(self):
        nrt = self.data / "stream" / "nrt"
        nrt.mkdir(parents=True)
        (self.data / "stream" / "che_do.json").write_text('{"che_do": "nrt"}', encoding="utf-8")
        granule = {"ten": "g1", "quy_dao": 47554, "so_diem": 30, "so_diem_qa": 20, "nap_bu": False,
                   "chup_vn_tu": "2026-12-17T06:08:48Z", "chup_vn_den": "2026-12-17T06:13:16Z",
                   "cmr": "2026-12-17T06:56:43Z", "tre_nasa_phut": 43.4}
        (nrt / "granule.jsonl").write_text(json.dumps(granule) + "\n", encoding="utf-8")
        # cùng một ô rơi vào hai lô: bản đồ cộng tổng CO và số điểm, cảnh báo giữ bản ghi nhiều điểm hơn
        cell = {"qd": 47554, "ngay_vn": "2026-12-17", "o_lat": 5, "o_lon": 6, "chup_utc": "2026-12-17T06:10:00Z",
                "nguong": 0.04, "trong_vn": True}
        (nrt / "o_luot.jsonl").write_text(json.dumps({**cell, "tong_co": 0.09, "so_diem": 2}) + "\n" +
                                          json.dumps({**cell, "tong_co": 0.03, "so_diem": 1}) + "\n", encoding="utf-8")
        alert = {"nguon": "nrt", "trong_vn": True, "quy_dao": 47554, "o_lat": 5, "o_lon": 6, "co_tb": 0.045,
                 "nguong": 0.04, "vuot_pct": 12.5, "gio_quet_utc": "2026-12-17T06:10:00", "tre_nasa_s": 2600,
                 "tre_xu_ly_s": 40, "tre_he_thong_s": 400, "tre_tong_s": 3000}
        (nrt / "canh_bao.jsonl").write_text(json.dumps({**alert, "so_diem": 2}) + "\n" +
                                            json.dumps({**alert, "so_diem": 1, "vuot_pct": 50}) + "\n" +
                                            json.dumps({**alert, "trong_vn": False, "o_lat": 9, "so_diem": 3}) + "\n",
                                            encoding="utf-8")
        data = self.client.get("/api/stream/nrt").json()
        self.assertEqual(data["mode"], "nrt")
        self.assertEqual(data["latest"]["alerts"], 1)
        self.assertEqual(data["alerts"][0]["vuot_pct"], 12.5)
        self.assertEqual(data["latest_live"]["system_seconds"], 400)
        self.assertEqual(data["days"], ["2026-12-17"])
        self.assertEqual(self.client.get("/api/analysis/stream").json()["alerts"], [])
        slice_ = self.client.get("/api/stream/nrt/map?orbit=47554").json()
        self.assertEqual(slice_["cells"], [[5, 6, 0.04, 3, 0.04]])
        self.assertEqual(slice_["marks"], [])
        self.assertEqual(self.client.get("/api/stream/nrt/map?day=2026-12-17").json()["cells"], slice_["cells"])
        self.assertEqual(self.client.get("/api/stream/nrt/map?orbit=1&day=2026-12-17").status_code, 422)

    def test_forecast_empty_and_invalid_horizon(self):
        data = self.client.get("/api/forecast").json()
        self.assertFalse(data["available"])
        self.assertEqual((data["tests"], data["checks"], data["observed"]), ([], [], []))
        self.assertEqual(self.client.get("/api/forecast/map?h=1").json()["cells"], [])
        self.assertEqual(self.client.get("/api/forecast/map?h=4").status_code, 422)

    def test_forecast_run_map_regions_and_checks(self):
        nrt = self.data / "stream" / "nrt"
        (nrt / "du_bao").mkdir(parents=True)
        pq.write_table(pa.table({"o_lat": [100, 101, 5], "o_lon": [40, 40, 6], "ty_le_dat_vn": [1.0, 0.6, 0.2],
                                 "vung_trong_tam": ["Hà Nội", "", ""]}), self.data / "o_luoi.parquet")
        cell = {"qd": 47568, "ngay_vn": "2026-12-18", "chup_utc": "2026-12-18T05:50:00Z", "nguong": 0.05, "trong_vn": True}
        # ô (5, 6) chỉ 20% đất liền: không tính vào trung bình vùng
        (nrt / "o_luot.jsonl").write_text("\n".join(json.dumps({**cell, **c}) for c in (
            {"o_lat": 100, "o_lon": 40, "tong_co": 0.12, "so_diem": 2},
            {"o_lat": 101, "o_lon": 40, "tong_co": 0.04, "so_diem": 1},
            {"o_lat": 5, "o_lon": 6, "tong_co": 0.9, "so_diem": 1})) + "\n", encoding="utf-8")
        horizon = {"phuong_phap": "hgb", "so_o_du_bao": 2, "so_o_vuot_p95": 1, "thieu_thoi_tiet": 0,
                   "vung": {"Cả nước": {"co_tb": 0.05, "so_o": 2}}, "danh_gia_test_2025": {}}
        run = {"chay_luc": "2026-12-18T14:10:00+07:00", "ngay_moc": "2026-12-18", "nguon": {},
               "o": [[100, 40], [101, 40], [102, 40]], "co_gan": [0.06, 0.04, None],
               "tam": [{**horizon, "h": h, "ngay_dich": f"2026-12-{18 + h}", "du_bao": [0.06, 0.04, None],
                        "nguong": [0.05, 0.05, 0.05]} for h in (1, 2, 3)]}
        (nrt / "du_bao" / "r1.json").write_text(json.dumps(run), encoding="utf-8")
        (nrt / "du_bao_lich_su.jsonl").write_text(json.dumps({"file": "r1.json"}) + "\n", encoding="utf-8")
        (nrt / "du_bao_doi_chieu.json").write_text(json.dumps([
            {"ngay_dich": "2026-12-18", "chay_luc": "2026-12-17T14:00:00+07:00", "h": 1, "rmse": 0.004, "vung": {}},
            {"ngay_dich": "2026-12-19", "chay_luc": "2026-12-18T14:00:00+07:00", "h": 1, "rmse": 0.005, "vung": {}}]),
            encoding="utf-8")
        option = {"rmse": 0.006, "mae": 0.004, "r2": 0.6}
        (self.data / "du_bao_danh_gia.json").write_text(json.dumps({"tam": [{
            "h": 1, "moc_tot_nhat": "tron_khi_hau_do_lech", "cai_thien_pct": 10.0, "so_dong_test": 9,
            "phuong_an": {"hgb": {**option, "rmse": 0.0054}, "tron_khi_hau_do_lech": option, "giu_co_gan_nhat": option,
                          "khi_hau_o_thang": option, "hgb_khong_thoi_tiet": option}}]}), encoding="utf-8")
        data = self.client.get("/api/forecast").json()
        self.assertTrue(data["available"])
        self.assertEqual(data["tests"][0]["best_baseline"], "tron_khi_hau_do_lech")
        self.assertEqual(data["tests"][0]["model"]["rmse"], 0.0054)
        observed = data["observed"][0]
        self.assertEqual(observed["day"], "2026-12-18")
        self.assertAlmostEqual(observed["Cả nước"]["co_tb"], 0.05)
        self.assertEqual(observed["Hà Nội"], {"co_tb": 0.06, "so_o": 1})
        self.assertEqual(observed["TP.HCM"], {"co_tb": None, "so_o": 0})
        self.assertEqual([row["ngay_dich"] for row in data["checks"]], ["2026-12-19", "2026-12-18"])
        slice_ = self.client.get("/api/forecast/map?h=2").json()
        self.assertEqual(slice_["day"], "2026-12-20")
        self.assertEqual(slice_["cells"], [[100, 40, 0.06, None, 0.05], [101, 40, 0.04, None, 0.05]])
        self.assertEqual(slice_["marks"], [[100, 40]])


class AssistantApi(unittest.TestCase):
    """Trợ lý với lệnh giả (tests/claude_gia.py) thay cho Claude Code CLI."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.source = Sources(APP.parent)

    def client(self, command=None, **options):
        helper = Assistant(APP.parent, self.source.docs, Path(self.folder.name), command=command, **options)
        return TestClient(create_app(self.source, helper))

    @staticmethod
    def events(response):
        return [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]

    def ask(self, client, **extra):
        return client.post("/api/tro-ly/hoi", json={"question": "P95 ô–tháng là gì?", "screen": "du-bao", **extra})

    def test_streams_answer_from_command_in_env(self):
        with mock.patch.dict(os.environ, {"TRO_LY_LENH": FAKE + " ok {model}"}):
            client = self.client()
        self.assertTrue(client.get("/api/tro-ly").json()["bat"])
        response = self.ask(client, model="sonnet", item={"title": "Độ tin cậy theo tầm", "text": "Ngày mai RMSE 0,00492"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["content-type"].startswith("text/event-stream"))
        events = self.events(response)
        self.assertEqual(events[0], {"t": "start", "model": "claude-sonnet-5-5"})
        self.assertEqual("".join(e["text"] for e in events if e["t"] == "delta"), "**P95** là mức cao bất thường. [có ngữ cảnh]")
        self.assertEqual(events[-1]["t"], "done")
        log = (Path(self.folder.name) / "lich_su.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(log[-1])["muc"], "Độ tin cậy theo tầm")

    def test_missing_or_disabled_cli(self):
        for command in ("khong_co_lenh_nay_xyz -p", "tat"):
            client = self.client(command)
            self.assertFalse(client.get("/api/tro-ly").json()["bat"])
            response = self.ask(client)
            self.assertEqual(response.status_code, 503)
            self.assertIn("chưa bật trên máy này", response.json()["detail"])
        events = self.events(self.ask(self.client(FAKE + " loi")))
        self.assertEqual(events[-1]["t"], "error")

    def test_time_limit_stops_command(self):
        client = self.client(FAKE + " cham", time_limit=2)
        events = self.events(self.ask(client))
        self.assertEqual(events[-1]["code"], "qua_gio")
        self.assertLess(events[-1]["total_ms"], 10_000)
        self.assertEqual(self.ask(client).status_code, 200)  # đã trả chỗ chạy

    def test_bad_request_and_prompt_size(self):
        client = self.client(FAKE + " ok")
        self.assertEqual(client.post("/api/tro-ly/hoi", json={"question": ""}).status_code, 422)
        self.assertEqual(client.post("/api/tro-ly/hoi", json={"question": "a", "model": "opus"}).status_code, 422)
        prompt = build_prompt(self.source.docs, {"question": "ACC là gì?", "screen": "du-bao",
                                                 "history": [{"role": "user", "text": "x" * 5000}] * 10})
        self.assertIn("<tai_lieu>", prompt)
        self.assertLessEqual(len(prompt), 12_000)

    def test_screen_numbers_without_item(self):
        """Bấm Hỏi chung (không chọn thẻ) vẫn gửi số đang hiện; system prompt dặn ưu tiên số đó hơn nhật ký."""
        numbers = "Dự báo cột CO · Mốc 18/12/2026 · chạy 20:24 18/12/2026\nÔ vượt P95 · 959 · trên 2.787 ô đất liền VN"
        prompt = build_prompt(self.source.docs, {"question": "Có bao nhiêu ô vượt P95?", "screen": "du-bao",
                                                 "screen_numbers": numbers})
        self.assertIn("<so_tren_man>\n" + numbers, prompt)
        self.assertNotIn("<muc_duoc_hoi>", prompt)
        self.assertLess(prompt.index("<tai_lieu>"), prompt.index("<so_tren_man>"))  # số trên màn nằm sát câu hỏi
        self.assertIn("ưu tiên chúng hơn số trong <tai_lieu>", SYSTEM_PROMPT)


if __name__ == "__main__":
    unittest.main()
