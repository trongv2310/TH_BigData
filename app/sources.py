"""Nguồn dữ liệu của dashboard. Mọi chỉ số giữ đơn vị và xuất xứ."""
import csv
import json
import math
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from itertools import islice
from statistics import correlation, fmean

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds

from experiments import EVIDENCE, STAGES
from metric_labels import METRIC_TERMS, OPTION_TERMS

GRID_LAT = 8.2
GRID_LON = 102.1
GRID_STEP = 0.1
GRID_SIZE = (152, 74)
META_FIELDS = ("giai_doan", "thi_nghiem", "chi_so", "phuong_an", "nhan", "ghi_chu", "lan_chay", "don_vi")
METRIC_GROUP_FIELDS = ("giai_doan", "thi_nghiem", "chi_so", "phuong_an", "nhan", "don_vi")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def clean(value):
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    return value


def numeric(value):
    try:
        return clean(float(value))
    except (TypeError, ValueError):
        return None


def read_jsonl(path):
    if not path.is_file():
        return []
    # Nếu tiến trình ghi đang nối dòng cuối, lần đọc sau nhận đủ dòng đó.
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    rows = []
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            if index != len(lines) - 1:
                raise
    return clean(rows)


def read_tail(path, count):
    """Đọc các dòng hoàn chỉnh mới nhất trong tệp tăng dần."""
    if not path or not path.is_file():
        return []
    with path.open("rb") as file:
        pos = file.seek(0, 2)
        chunks = []
        lines = 0
        while pos > 0 and lines < count + 1:
            size = min(16384, pos)
            pos -= size
            file.seek(pos)
            chunk = file.read(size)
            lines += chunk.count(b"\n")
            chunks.append(chunk)
    rows = b"".join(reversed(chunks)).split(b"\n")
    if pos:
        rows = rows[1:]
    rows = [row for row in rows if row.strip()]
    recent = []
    for index, row in enumerate(rows[-count:]):
        try:
            recent.append(json.loads(row.decode("utf-8-sig")))
        except (UnicodeDecodeError, json.JSONDecodeError):
            if index != min(count, len(rows)) - 1:
                raise
    return clean(recent)


def safe_file(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Tên tệp nằm ngoài thư mục nguồn.")
    return path


class Sources:
    def __init__(self, project, data=None, metrics=None, docs=None):
        self.project = project.resolve()
        self.data = (data or self.project / "data" / "app").resolve()
        self.metrics = (metrics or self.project / "metrics" / "so_do.jsonl").resolve()
        if self.metrics.is_dir():
            self.metrics /= "so_do.jsonl"
        self.docs = (docs or self.project / "docs").resolve()

    def numbers(self):
        if not self.metrics.is_file():
            return []
        stat = self.metrics.stat()
        return self._numbers(stat.st_mtime_ns, stat.st_size)

    @lru_cache(maxsize=2)
    def _numbers(self, modified, size):
        return list(reversed(sorted(read_jsonl(self.metrics), key=lambda row: row.get("thoi_diem", ""))))

    def overview(self):
        rows = self.numbers()

        def find(experiment, name, option=None, label=None):
            return next((r for r in rows if r["thi_nghiem"] == experiment and r["chi_so"] == name
                         and (option is None or r["phuong_an"] == option)
                         and (label is None or r["nhan"] == label)), None)

        locations = [
            ("orbits", find("tong_ket_s5p", "so_file")),
            ("rows", find("tao_o_ngay", "so_dong_vao", "qa_0_5")),
            ("raw", find("tong_ket_luu_tru", "dung_luong", "tho", "s5p_co")),
            ("parquet", find("tong_ket_luu_tru", "dung_luong", "parquet_zstd", "s5p_co")),
            ("cells", find("tao_o_ngay", "so_dong_o_ngay", "qa_0_5")),
            ("fires", find("tao_o_ngay", "firms_trong_khung", "qa_0_5")),
            ("coverage", find("do_phu", "ti_le_phu_tb")),
            ("dry_co", find("co_theo_mua", "co_tb", "mua_kho_t1_t4", "Cả nước")),
            ("wet_co", find("co_theo_mua", "co_tb", "mua_mua_t6_t10", "Cả nước")),
            ("clusters", find("kmeans", "k_chon")),
            ("exceedances", find("nguong", "so_o_ngay", "vuot_nguong")),
            ("replay_delay", find("stream", "do_tre_tb", "trigger_5s")),
        ]
        status_path = self.docs / "STATUS.md"
        status_text = status_path.read_text(encoding="utf-8-sig") if status_path.is_file() else ""
        status = {}
        mode = "pending"
        for line in status_text.splitlines():
            if line.startswith("## "):
                mode = {"xong": "done", "đã xong": "done", "đang làm": "active"}.get(line[3:].strip().lower(), "pending")
            if mode == "pending":
                continue
            table_stage = re.match(r"^\|\s*(\d\d)\s*\|", line)
            if table_stage:
                status[table_stage[1]] = mode
            elif line.startswith("- "):
                for match in re.finditer(r"\bGĐ\s*(\d\d)(?:\s*[–-]\s*(?:GĐ\s*)?(\d\d))?", line):
                    start, end = int(match[1]), int(match[2] or match[1])
                    for number in range(start, end + 1):
                        status[f"{number:02}"] = mode
        catalog = self.catalog()
        return {
            "kpi": dict(locations),
            "span": [catalog["days"][0], catalog["days"][-1]] if catalog["days"] else [],
            "latest": catalog["days"][-1] if catalog["days"] and catalog["has_cells"] else None,
            "stages": [{"id": key, "title": name, "state": status.get(key, "pending")}
                       for key, name in STAGES.items()],
            "updated": rows[0]["thoi_diem"] if rows else None,
            "season_image": self.figure("04-ban-do-co-mua.png"),
        }

    def find_export(self, *names):
        return next((self.data / name for name in names if (self.data / name).exists()), None)

    def summary_path(self, stem):
        file = self.find_export(f"{stem}.parquet", stem, f"{stem}.csv", f"gd05/{stem}.parquet", f"gd05/{stem}.csv")
        if file:
            return file
        existing = self.project / "data" / "ket_qua" / f"{stem}.csv"
        phase5 = existing.parent / "gd05" / existing.name
        return next((path for path in (existing, phase5) if path.is_file()), None)

    def summary(self, stem):
        path = self.summary_path(stem)
        if not path:
            return []
        return read_csv(path) if path.suffix == ".csv" else clean(ds.dataset(path, format="parquet").to_table().to_pylist())

    def figure(self, name):
        for root, group in ((self.data, "export"), (self.docs / "hinh", "hinh")):
            if (root / name).is_file():
                return f"/media/{group}/{name}"
        return None

    def boundary(self):
        local = self.project / "data" / "raw" / "ranh_gioi" / "gadm41_VNM_0.json"
        return self.find_export("ranh_gioi_vn.geojson", "vn.geojson", "vn_boundary.geojson", "gadm41_VNM_0.json") or (local if local.is_file() else None)

    def cells_path(self):
        return self.find_export("o_ngay", "o_ngay.parquet", "grid_daily", "grid_daily.parquet")

    def fires_path(self):
        return self.find_export("firms", "firms.parquet", "firms_points", "firms_points.parquet", "diem_chay.parquet", "firms.csv")

    def catalog(self):
        coverage = self.summary("do_phu_ngay")
        cells = self.cells_path()
        days = sorted({str(row["ngay"])[:10] for row in coverage if row.get("ngay")})
        if cells and not days:
            stat = cells.stat()
            days = self._cell_days(cells, stat.st_mtime_ns)
        return {"days": days, "months": sorted({day[:7] for day in days}),
                "has_cells": bool(cells), "has_fires": bool(self.fires_path())}

    @lru_cache(maxsize=2)
    def _cell_days(self, path, modified):
        dataset = open_dataset(path)
        name = column(dataset, "ngay", "date", "day")
        values = set()
        for batch in dataset.to_batches(columns=[name], batch_size=65536):
            values.update(str(value)[:10] for value in pc.unique(batch.column(0)).to_pylist() if value)
        return sorted(values)

    def map_slice(self, period, include_fires):
        # Validate the calendar independently of path and Arrow syntax.
        start, stop = period_bounds(period)
        cells_path = self.cells_path()
        monthly_path = self.find_export("luoi_thang.parquet") if len(period) == 7 else None
        cells = self._grid_slice(monthly_path or cells_path, period, start, stop, bool(monthly_path)) if monthly_path or cells_path else []
        fire_path = self.fires_path()
        fires = self._fire_slice(fire_path, period, start, stop) if include_fires and fire_path else []
        return {"period": period, "cells": cells, "fires": fires,
                "has_cells": bool(monthly_path or cells_path), "has_fires": bool(fire_path),
                "fire_count": sum(row[2] for row in fires)}

    def _grid_slice(self, path, period, start, stop, monthly=False, precise=False, land_only=False):
        dataset = open_dataset(path)
        y = column(dataset, "o_lat", "grid_y")
        x = column(dataset, "o_lon", "grid_x")
        co = column(dataset, "co_tb", "co_mean", "co")
        pixels = column(dataset, "so_diem_anh", "pixel_count", required=False)
        selected = [y, x, co] + ([pixels] if pixels else [])
        if monthly:
            filter_expr = ds.field("thang") == period
        else:
            day = column(dataset, "ngay", "date", "day")
            filter_expr = period_filter(dataset, day, period, start, stop)
        if land_only and "ty_le_dat_vn" in dataset.schema.names:
            filter_expr &= ds.field("ty_le_dat_vn") >= 0.5
        table = dataset.to_table(columns=selected, filter=filter_expr)
        if not pixels:
            pixels = "pixel_count"
            table = table.append_column(pixels, pa.nulls(len(table), type=pa.int64()))
        if len(period) == 7 and not monthly:
            # One equal weight per observed cell-day. Pixel count stays a separate measure.
            table = table.group_by([y, x]).aggregate([(co, "mean"), (pixels, "sum")])
        return [
            [iy, ix, v if precise else round(v, 6), count]
            for iy, ix, v, count in zip(*(col.to_pylist() for col in table.columns))
            if iy is not None and ix is not None and v is not None and math.isfinite(v)
        ]

    def _fire_slice(self, path, period, start, stop):
        if path.suffix == ".csv":
            rows = read_csv(path)
            rows = [row for row in rows if str(row.get("ngay_vn", row.get("ngay", row.get("date", "")))).startswith(period)]
            points = [(numeric(row.get("latitude", row.get("lat"))), numeric(row.get("longitude", row.get("lon")))) for row in rows]
        else:
            dataset = open_dataset(path)
            day = column(dataset, "ngay_vn", "ngay", "date", "day")
            lat = column(dataset, "latitude", "lat", "vi_do")
            lon = column(dataset, "longitude", "lon", "kinh_do")
            table = dataset.to_table(columns=[lat, lon], filter=period_filter(dataset, day, period, start, stop))
            points = zip(table[lat].to_pylist(), table[lon].to_pylist())
        bounds = (GRID_LAT + GRID_SIZE[0] * GRID_STEP, GRID_LON + GRID_SIZE[1] * GRID_STEP)
        points = [(lat, lon) for lat, lon in points if lat is not None and lon is not None
                  and GRID_LAT <= lat <= bounds[0] and GRID_LON <= lon <= bounds[1]]
        if len(period) == 10:
            return [[round(lat, 5), round(lon, 5), 1] for lat, lon in points]
        grouped = Counter((min(GRID_SIZE[0] - 1, math.floor((lat - GRID_LAT) / GRID_STEP + 1e-9)),
                           min(GRID_SIZE[1] - 1, math.floor((lon - GRID_LON) / GRID_STEP + 1e-9))) for lat, lon in points)
        return [[round(GRID_LAT + (iy + .5) * GRID_STEP, 3), round(GRID_LON + (ix + .5) * GRID_STEP, 3), count]
                for (iy, ix), count in grouped.items()]

    def cell(self, lat, lon):
        path = self.cells_path()
        if path is None:
            return {"rows": [], "available": False}
        dataset = open_dataset(path)
        y = column(dataset, "o_lat", "grid_y")
        x = column(dataset, "o_lon", "grid_x")
        day = column(dataset, "ngay", "date", "day")
        co = column(dataset, "co_tb", "co_mean", "co")
        table = dataset.to_table(columns=[day, co], filter=(ds.field(y) == lat) & (ds.field(x) == lon))
        rows = [[str(d)[:10], round(v, 6)] for d, v in zip(table[day].to_pylist(), table[co].to_pylist())
                if d is not None and v is not None and math.isfinite(v)]
        return {"lat": lat, "lon": lon, "available": True, "rows": sorted(rows)}

    def trends(self):
        regions = {"TP.HCM", "Cả nước"}

        def series(rows):
            return sorted([
                {"period": str(row.get("thang", row.get("ngay", ""))), "region": row["vung"],
                 "co": numeric(row.get("co_tb")), "rain": numeric(row.get("mua_tb_mm", row.get("mua_tb"))),
                 "wind": numeric(row.get("gio_tb_ms", row.get("gio_tb"))), "fire": numeric(row.get("so_diem_chay")),
                 "cells": numeric(row.get("so_o_ngay", row.get("so_o")))}
                for row in rows if row.get("vung") in regions
            ], key=lambda row: row["period"])

        monthly = series(self.summary("co_thang_vung") or self.summary("vung_thang"))
        daily = series(self.summary("co_ngay_vung"))
        seasons = [r for r in reversed(self.numbers()) if r["thi_nghiem"] == "co_theo_mua" and r["nhan"] in regions]
        return {"monthly": monthly, "daily": daily, "seasons": seasons}

    def fire_preview(self):
        """Pearson theo vùng–ngày. Độ trễ d nghĩa là cháy xảy ra trước ngày đo CO d ngày."""
        co = self.summary("co_ngay_vung")
        fire = self.summary("chay_ngay_vung")
        if not co or not fire:
            return {}
        first = date.fromisoformat(min(str(row["ngay"]) for row in co))
        last = date.fromisoformat(max(str(row["ngay"]) for row in co))
        # Chỉ điền 0 trong kỳ thu thập. Giữ ngày đầu/cuối có FIRMS dù thiếu CO.
        first = min(first, date.fromisoformat(min(str(row["ngay"]) for row in fire)))
        last = max(last, date.fromisoformat(max(str(row["ngay"]) for row in fire)))
        by_region = defaultdict(dict)
        regions = {row["vung"] for row in co}
        for row in fire:
            if row["vung"] in regions and row.get("loai_vung") != "vung6":
                by_region[row["vung"]][str(row["ngay"])] = row["so_diem_chay"]
        output = {}
        for region in sorted(regions):
            observations = [(date.fromisoformat(str(row["ngay"])), row["co_tb"]) for row in co
                            if row["vung"] == region and numeric(row["co_tb"]) is not None]
            output[region] = {}
            for lag in range(3):
                points = [[by_region[region].get((day - timedelta(days=lag)).isoformat(), 0), round(value, 6), day.isoformat()]
                          for day, value in observations if first <= day - timedelta(days=lag) <= last]
                r = None
                if len(points) > 1:
                    try:
                        x, y, _ = zip(*points)
                        r = correlation(x, y)
                    except (ValueError, ArithmeticError):
                        pass
                output[region][str(lag)] = {"r": r, "points": sorted(points, key=lambda p: p[2])}
        return output

    def analysis(self, topic):
        if topic == "stream":
            state = self.find_export("stream/trang_thai.json", "stream/status.json", "streaming.json", "stream_status.json")
            alerts = self.find_export("stream/canh_bao.jsonl")
            batches = self.find_export("stream/so_do_stream.jsonl")
            recent_alerts = [row for row in reversed(read_tail(alerts, 50)) if row.get("trong_vn") is True]
            recent = read_tail(batches, 40)
            latest = recent[-1] if recent else {}
            stamp = latest.get("thoi_diem")
            if stamp:
                # Consumer nối cảnh báo trước số đo. Chờ số đo cùng lô để các thẻ và bảng đồng bộ.
                recent_alerts = [row for row in recent_alerts if row.get("thoi_gian_canh_bao", stamp) <= stamp]
            comparison = self.find_export("stream/kiem_cheo_ngay.json")
            check = None
            if comparison:
                daily = json.loads(comparison.read_text(encoding="utf-8-sig"))
                counts = {key: sum(row[key] for row in daily)
                          for key in ("chung", "canh_bao_batch", "canh_bao_stream")}
                check = {**counts, "days": len(daily),
                         "batch_match_pct": 100 * counts["chung"] / counts["canh_bao_batch"]
                         if counts["canh_bao_batch"] else None,
                         "stream_match_pct": 100 * counts["chung"] / counts["canh_bao_stream"]
                         if counts["canh_bao_stream"] else None}
            streaming = clean(json.loads(state.read_text(encoding="utf-8-sig"))) if state else {}
            if not streaming and latest:
                seen = datetime.fromisoformat(stamp) if stamp else None
                is_demo = latest.get("phuong_an") == "demo"
                # đồng hồ WSL (nơi ghi số đo) có thể chạy nhanh hơn Windows vài chục giây, nên cho phép lệch âm
                fresh = seen and seen.tzinfo and -120 <= (datetime.now(timezone.utc) - seen).total_seconds() <= 45
                streaming = {"status": "replay" if is_demo and fresh else "off", "updated_at": stamp,
                             "latency_seconds": latest.get("do_tre_tb_s"), "p95_seconds": latest.get("do_tre_p95_s"),
                             "batch": latest.get("batch"), "experiment": latest.get("phuong_an"),
                             "batch_alerts": latest.get("so_canh_bao"), "trigger": latest.get("trigger")}
                seconds = latest.get("giay_xu_ly")
                if seconds and latest.get("so_ban_ghi") is not None:
                    streaming["rows_per_second"] = latest["so_ban_ghi"] / seconds
            return {"state": streaming, "alerts": recent_alerts,
                    "batches": recent, "cross_check": check,
                    "metrics": [row for row in self.numbers() if row["giai_doan"] == "06"][:100]}
        if topic == "fire":
            return {"lag": self.first_summary("tuong_quan_tre", "tuong_quan", "co_diem_chay_tre", "fire_lag"),
                    "preview": self.fire_preview(),
                    "figures": self.stage_figures("05", ("tuong-quan", "diem-chay", "chay-co", "do-tre", "scatter"))}
        cluster_cells = self.summary("cum_o")
        forecast = self.summary("hoi_quy_vung_ngay")
        catalog = self.catalog()
        metrics = self.numbers()
        return {
            "correlations": self.summary("tuong_quan"),
            "seasons": [row for row in metrics if row["thi_nghiem"] == "co_theo_mua"],
            "clusters": self.first_summary("cum_tom_tat", "cum", "kmeans_tom_tat", "kmeans"),
            "cluster_cells": [[int(row["o_lat"]), int(row["o_lon"]), int(row["cum"]), None] for row in cluster_cells],
            "models": self.first_summary("hoi_quy_ket_qua", "chi_so_du_bao", "hoi_quy", "ket_qua_hoi_quy", "model_metrics"),
            "forecast": [row for row in forecast if row.get("vung") in {"TP.HCM", "Cả nước"}],
            "predictions": self.first_summary("du_bao_mau", "du_bao", "predictions"),
            "anomalies": self.summary("bat_thuong_thang") or self.first_summary("bat_thuong_mau", "bat_thuong", "vuot_p95", "anomalies"),
            "threshold_available": bool(self.summary_path("nguong_p95") and self.cells_path()),
            "latest": catalog["days"][-1] if catalog["days"] else None,
            "first_day": catalog["days"][0] if catalog["days"] else None,
            "figures": self.stage_figures("05", ("cum", "kmeans", "du-bao", "hoi-quy", "p95", "bat-thuong")),
            "metrics": [row for row in metrics if row["giai_doan"] == "05"],
        }

    def anomalies_on(self, day):
        thresholds = self.summary_path("nguong_p95")
        cells = self.cells_path()
        if not thresholds or not cells:
            return {"available": False, "rows": [], "count": 0}
        month = int(day[5:7])
        if thresholds.suffix == ".csv":
            rows = [row for row in read_csv(thresholds) if int(row["thang_trong_nam"]) == month]
        else:
            dataset = open_dataset(thresholds)
            key = "thang_trong_nam"
            flag = month if pa.types.is_integer(dataset.schema.field(key).type) else str(month)
            rows = dataset.to_table(filter=ds.field(key) == flag).to_pylist()
        by_cell = {(int(row["o_lat"]), int(row["o_lon"])): row for row in rows}
        start, stop = period_bounds(day)
        findings = []
        for iy, ix, value, _ in self._grid_slice(cells, day, start, stop, precise=True, land_only=True):
            threshold = by_cell.get((iy, ix))
            if not threshold:
                continue
            limit = numeric(threshold["nguong"])
            if limit is None or limit <= 0 or value <= limit:
                continue
            findings.append({"o_lat": iy, "o_lon": ix, "co_tb": value, "nguong": limit,
                             "vuot_pct": round(100 * (value / limit - 1), 2),
                             "nguon_nguong": threshold.get("nguon_nguong"), "vung": threshold.get("vung")})
        findings.sort(key=lambda row: -row["vuot_pct"])
        return {"available": True, "rows": findings[:50], "count": len(findings)}

    # ---- Dữ liệu thật (NRT, GĐ09): producer_nrt.py và consumer ghi trong data/app/stream/nrt/ ----
    def nrt_dir(self):
        return self.data / "stream" / "nrt"

    def nrt_files(self):
        root = self.nrt_dir()
        stamps = []
        for name in ("granule.jsonl", "canh_bao.jsonl", "o_luot.jsonl", "so_do_stream.jsonl"):
            path = root / name
            stamps.append((path.stat().st_mtime_ns, path.stat().st_size) if path.is_file() else (0, 0))
        return tuple(stamps)

    @lru_cache(maxsize=2)
    def _nrt_tables(self, stamps):
        root = self.nrt_dir()
        granules = read_jsonl(root / "granule.jsonl")
        alerts = {}
        for row in read_jsonl(root / "canh_bao.jsonl"):
            if row.get("nguon") != "nrt" or row.get("trong_vn") is not True:
                continue
            # Một lượt bay có thể rơi vào hai lô: giữ bản ghi gom nhiều điểm ảnh nhất của mỗi quỹ đạo × ô.
            key = (row["quy_dao"], row["o_lat"], row["o_lon"])
            if key not in alerts or row["so_diem"] > alerts[key]["so_diem"]:
                alerts[key] = row
        cells = defaultdict(lambda: [0.0, 0, None, False, None, None])
        for row in read_jsonl(root / "o_luot.jsonl"):
            cell = cells[(row["qd"], row["o_lat"], row["o_lon"])]
            cell[0] += row["tong_co"]
            cell[1] += row["so_diem"]
            cell[2] = row.get("nguong")
            cell[3] = bool(row.get("trong_vn"))
            cell[4] = row["ngay_vn"]
            cell[5] = min(filter(None, (cell[5], row.get("chup_utc"))))
        passes = {}
        for row in granules:
            item = passes.setdefault(row["quy_dao"], {"quy_dao": row["quy_dao"], "granules": [], "pixels": 0,
                                                       "pixels_qa": 0, "backfill": True, "captured": None})
            item["granules"].append(row["ten"])
            item["pixels"] += row["so_diem"]
            item["pixels_qa"] += row["so_diem_qa"]
            item["backfill"] = item["backfill"] and row["nap_bu"]
            if row.get("chup_vn_tu") and (not item["captured"] or row["chup_vn_tu"] < item["captured"]):
                item["captured"] = row["chup_vn_tu"]
                item["captured_end"] = row.get("chup_vn_den")
            item.setdefault("nasa", []).append(row["tre_nasa_phut"] if row["so_diem"] else None)
            item["published"] = max(filter(None, (item.get("published"), row.get("cmr"))))
        cell_count = Counter(key[0] for key in cells)
        for orbit, item in passes.items():
            found = [row for key, row in alerts.items() if key[0] == orbit]
            item.update(cells=cell_count.get(orbit, 0), alerts=len(found), nasa_minutes=mean(item.pop("nasa")),
                        processing_seconds=mean(row.get("tre_xu_ly_s") for row in found),
                        system_seconds=mean(row.get("tre_he_thong_s") for row in found),
                        total_seconds=mean(row.get("tre_tong_s") for row in found),
                        day=(datetime.fromisoformat(item["captured"].replace("Z", "+00:00")) + timedelta(hours=7)).date().isoformat()
                        if item["captured"] else None)
        ordered = sorted((item for item in passes.values() if item["captured"]), key=lambda item: item["captured"], reverse=True)
        return {"passes": ordered, "alerts": alerts, "cells": dict(cells)}

    def nrt_tables(self):
        return self._nrt_tables(self.nrt_files())

    def nrt_json(self, name):
        path = self.nrt_dir() / name
        if not path.is_file():
            return {}
        try:
            return clean(json.loads(path.read_text(encoding="utf-8-sig")))
        except json.JSONDecodeError:
            return {}   # producer đang thay tệp; lần làm mới sau đọc lại

    def stream_mode(self):
        path = self.data / "stream" / "che_do.json"
        try:
            return json.loads(path.read_text(encoding="utf-8-sig")).get("che_do") if path.is_file() else None
        except json.JSONDecodeError:
            return None

    def nrt(self):
        tables = self.nrt_tables()
        state = self.nrt_json("trang_thai.json")
        fires = self.nrt_json("firms_24h.json")
        batches = read_tail(self.nrt_dir() / "so_do_stream.jsonl", 30)
        mode = self.stream_mode()
        now = datetime.now(timezone.utc)

        def age(stamp):
            try:
                return (now - datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))).total_seconds()
            except ValueError:
                return None

        polled = age(state.get("cap_nhat"))
        # producer ghi trạng thái sau mỗi lần hỏi CMR; quá một chu kỳ + 5 phút không ghi thì coi như đã dừng
        running = mode == "nrt" and polled is not None and -120 <= polled <= state.get("chu_ky_s", 600) + 300
        # 60 ô vượt cao nhất của mỗi lượt bay; tổng số cảnh báo của lượt nằm trong passes[].alerts
        by_orbit = defaultdict(list)
        for row in tables["alerts"].values():
            by_orbit[row["quy_dao"]].append(row)
        alerts = [row for rows in by_orbit.values() for row in sorted(rows, key=lambda row: -row["vuot_pct"])[:60]]
        live = [item for item in tables["passes"] if not item["backfill"] and item["system_seconds"] is not None]
        return {
            "mode": mode, "running": running,
            "state": {key: state.get(key) for key in ("bat_luc", "hoi_luc", "hoi_ke_tiep", "chu_ky_s", "so_granule_cmr",
                                                      "so_granule_da_gui", "nap_bu_ngay", "loi_cuoi")},
            "next_pass": state.get("luot_ke_tiep"),
            "passes": tables["passes"],
            "latest": tables["passes"][0] if tables["passes"] else None,
            "latest_live": live[0] if live else None,
            "alerts": alerts, "alert_count": len(tables["alerts"]),
            "fires": {key: fires.get(key) for key in ("tai_luc", "so_diem", "nguon")} if fires else None,
            "batch": batches[-1] if batches else None,
            "days": sorted({item["day"] for item in tables["passes"] if item["cells"]}, reverse=True),
        }

    def nrt_map(self, orbit=None, day=None, include_fires=False):
        tables = self.nrt_tables()
        merged = defaultdict(lambda: [0.0, 0, None, False])
        for (qd, iy, ix), (total, count, threshold, land, cell_day, _) in tables["cells"].items():
            if (orbit is not None and qd != orbit) or (day is not None and cell_day != day):
                continue
            cell = merged[(iy, ix)]
            cell[0] += total
            cell[1] += count
            cell[2] = threshold
            cell[3] = land
        cells, marks = [], []
        for (iy, ix), (total, count, threshold, land) in merged.items():
            if not count:
                continue
            value = total / count
            cells.append([iy, ix, round(value, 6), count, threshold])
            if land and threshold and value > threshold:
                marks.append([iy, ix])
        fires = []
        if include_fires:
            # FIRMS 24 giờ chỉ khớp lượt bay của hôm nay; ngày cũ hơn không có điểm cháy để vẽ
            fires = [[lat, lon, 1] for lat, lon, *_ in self.nrt_json("firms_24h.json").get("diem", [])]
        return {"cells": cells, "marks": marks, "fires": fires, "fire_count": len(fires),
                "orbit": orbit, "day": day}

    # ---- Dự báo cột CO N ngày (GĐ10): pipeline/du_bao/chay_nrt.py ghi vào data/app/stream/nrt/ ----
    FORECAST_REGIONS = ("Cả nước", "Tây Bắc", "Hà Nội", "TP.HCM", "ĐBSCL")

    def land_regions(self):
        """{(o_lat, o_lon): vùng trọng tâm hoặc ''} cho ô ≥ 50% đất liền VN (cùng mặt nạ với cảnh báo và dự báo)."""
        path = self.data / "o_luoi.parquet"
        if not path.is_file():
            return {}
        return self._land_regions(path.stat().st_mtime_ns)

    @lru_cache(maxsize=1)
    def _land_regions(self, modified):
        rows = ds.dataset(self.data / "o_luoi.parquet", format="parquet").to_table(
            columns=["o_lat", "o_lon", "ty_le_dat_vn", "vung_trong_tam"]).to_pylist()
        return {(row["o_lat"], row["o_lon"]): row["vung_trong_tam"] or "" for row in rows if (row["ty_le_dat_vn"] or 0) >= 0.5}

    def forecast_runs(self):
        return read_jsonl(self.nrt_dir() / "du_bao_lich_su.jsonl")

    def forecast_file(self, run):
        path = safe_file(self.nrt_dir() / "du_bao", run["file"])
        return self._forecast_file(path, path.stat().st_mtime_ns) if path.is_file() else None

    @lru_cache(maxsize=4)
    def _forecast_file(self, path, modified):
        return clean(json.loads(path.read_text(encoding="utf-8-sig")))

    def observed_regions(self):
        """CO đo thật (NRTI) trung bình theo ngày và vùng, trên ô ≥ 50% đất liền VN có số đo."""
        land = self.land_regions()
        days = defaultdict(lambda: defaultdict(lambda: [0.0, 0, 0.0, 0]))
        for (qd, iy, ix), (total, count, *_, cell_day, _) in self.nrt_tables()["cells"].items():
            if (iy, ix) in land and count:
                cell = days[cell_day][(iy, ix)]
                cell[0] += total
                cell[1] += count
        result = []
        for day in sorted(days):
            values = {key: total / count for key, (total, count, *_) in days[day].items()}
            row = {"day": day}
            for region in self.FORECAST_REGIONS:
                picked = [v for key, v in values.items() if region == "Cả nước" or land[key] == region]
                row[region] = {"co_tb": fmean(picked) if picked else None, "so_o": len(picked)}
            result.append(row)
        return result

    def forecast(self):
        evaluation_path = self.data / "du_bao_danh_gia.json"
        evaluation = clean(json.loads(evaluation_path.read_text(encoding="utf-8-sig"))) if evaluation_path.is_file() else None
        runs = self.forecast_runs()
        latest = self.forecast_file(runs[-1]) if runs else None
        checks_path = self.nrt_dir() / "du_bao_doi_chieu.json"
        try:
            checks = clean(json.loads(checks_path.read_text(encoding="utf-8-sig"))) if checks_path.is_file() else []
        except json.JSONDecodeError:
            checks = []   # chay_nrt.py đang ghi lại tệp
        run = None
        if latest:
            run = {key: latest[key] for key in ("chay_luc", "ngay_moc", "nguon")}
            run["horizons"] = [{key: item[key] for key in ("h", "ngay_dich", "phuong_phap", "so_o_du_bao", "so_o_vuot_p95",
                                                         "thieu_thoi_tiet", "vung", "danh_gia_test_2025")}
                               for item in latest["tam"]]
        chosen = (evaluation or {}).get("chon_tam")
        horizons = chosen["tam_dat"] if chosen else [item["h"] for item in (evaluation or {}).get("tam", [])]
        choice = None
        if chosen:
            choice = {"N": chosen["N"], "horizons": horizons, "acc_threshold": chosen["nguong_acc"],
                      "autocorrelation": [{"lag": row["tre"], "r": row["r"]} for row in chosen["tu_tuong_quan"]],
                      "by_h": [{"h": row["h"], "acc": row["acc"], "acc_ci": row["acc_ci"], "acc_persistence": row["acc_giu_co_gan_nhat"],
                                "ss": row["ss"], "ss_ci": row["ss_ci"], "rmse": row["rmse"],
                                "passed": row["dat_acc"] and row["dat_ss"]} for row in chosen["theo_h"]]}
        tests = []
        for item in (evaluation or {}).get("tam", []):
            if item["h"] not in horizons:
                continue
            options = item["phuong_an"]
            best = item["moc_tot_nhat"]
            tests.append({"h": item["h"], "model": {k: options["hgb"][k] for k in ("rmse", "mae", "r2")},
                          "best_baseline": best, "baseline": {k: options[best][k] for k in ("rmse", "mae", "r2")},
                          "persistence": options["giu_co_gan_nhat"]["rmse"], "climatology": options["khi_hau_o_thang"]["rmse"],
                          "no_weather": options["hgb_khong_thoi_tiet"]["rmse"], "improvement_pct": item["cai_thien_pct"],
                          "test_rows": item["so_dong_test"], "p95": item.get("vuot_p95", {}).get("hgb")})
        return {"available": bool(run), "evaluated": bool(tests), "run": run, "runs": len(runs),
                "tests": tests, "choice": choice, "names": (evaluation or {}).get("ten_phuong_an", {}),
                "observed": self.observed_regions(), "checks": sorted(checks, key=lambda row: (row["ngay_dich"], row["chay_luc"]), reverse=True)}

    def forecast_map(self, horizon):
        runs = self.forecast_runs()
        latest = self.forecast_file(runs[-1]) if runs else None
        if not latest:
            return {"cells": [], "marks": [], "fires": [], "fire_count": 0, "day": None}
        item = next((entry for entry in latest["tam"] if entry["h"] == horizon), None)
        if not item:
            raise ValueError("Không có tầm dự báo này.")
        cells, marks = [], []
        for (iy, ix), value, threshold in zip(latest["o"], item["du_bao"], item["nguong"]):
            if value is None:
                continue
            cells.append([iy, ix, value, None, threshold])
            if threshold is not None and value > threshold:
                marks.append([iy, ix])
        return {"cells": cells, "marks": marks, "fires": [], "fire_count": 0, "day": item["ngay_dich"], "h": horizon}

    def first_summary(self, *names):
        for name in names:
            path = self.summary_path(name)
            if not path:
                continue
            if path.suffix == ".csv":
                with path.open(encoding="utf-8-sig", newline="") as file:
                    return list(islice(csv.DictReader(file), 100))
            return clean(ds.dataset(path, format="parquet").head(100).to_pylist())
        return []

    def stage_figures(self, stage, tokens):
        return [{"title": path.stem[3:].replace("-", " ").capitalize(), "url": self.figure(path.name)}
                for path in sorted((self.docs / "hinh").glob(f"{stage}-*.png"))
                if any(token in path.stem for token in tokens)]

    def metric_catalog(self):
        group = defaultdict(lambda: defaultdict(Counter))
        rows = self.numbers()
        for row in rows:
            group[row["giai_doan"]][row["thi_nghiem"]][row["chi_so"]] += 1
        rerun = next((row["gia_tri"] for row in rows if row["giai_doan"] == "06"
                      and row["thi_nghiem"] == "chay_lai_toan_bo" and row["chi_so"] == "thoi_gian_tong"), None)
        return {"count": len(rows), "groups": group, "evidence": EVIDENCE, "stages": STAGES,
                "metric_terms": METRIC_TERMS, "option_terms": OPTION_TERMS,
                "flow": self.data_flow(rows), "rerun_seconds": rerun,
                "rerun_figure": self.figure("06-chay-lai-toan-bo.png") if rerun is not None else None}

    def data_flow(self, metrics):
        def metric(stage, names, experiment=None, option=None, dataset=None):
            return next((
                {"value": row["gia_tri"], "unit": row["don_vi"], "source": "metrics/so_do.jsonl"}
                for row in metrics
                if row["giai_doan"] == stage and row["chi_so"] in names
                and (experiment is None or row["thi_nghiem"] == experiment)
                and (option is None or row["phuong_an"] == option)
                and (dataset is None or dataset in (row["nhan"], row["phuong_an"]))
            ), None)

        manifest = self.data / "danh_muc.json"
        try:
            exports = json.loads(manifest.read_text(encoding="utf-8-sig"))
        except (FileNotFoundError, json.JSONDecodeError):
            exports = {}

        def exported(dataset, field, unit, divisor=1):
            value = exports.get(dataset, {}).get(field)
            if isinstance(value, (int, float)):
                return {"value": value / divisor, "unit": unit, "source": "data/app/danh_muc.json"}
            return None

        return [
            {"title": "Thô .nc", "detail": "Sentinel-5P đã cắt khung",
             "volume": metric("03", {"dung_luong"}, "tong_ket_luu_tru", "tho", "s5p_co"),
             "count": metric("02", {"so_file"}, "tong_ket_s5p")},
            {"title": "Parquet trên HDFS", "detail": "s5p_co · nén zstd",
             "volume": metric("03", {"dung_luong"}, "tong_ket_luu_tru", "parquet_zstd", "s5p_co"),
             "count": metric("04", {"so_dong_vao"}, "tao_o_ngay", "qa_0_5")},
            {"title": "Bảng ô–ngày", "detail": "o_ngay · QA > 0,5",
             "volume": metric("04", {"dung_luong", "dung_luong_bang"}, dataset="o_ngay")
             or exported("o_ngay", "kb", "MiB", 1024),
             "count": metric("04", {"so_dong_o_ngay"}, "tao_o_ngay", "qa_0_5")},
            {"title": "Bảng app", "detail": "CO theo tháng × vùng",
             "volume": metric("07", {"dung_luong", "dung_luong_xuat"}, dataset="co_thang_vung")
             or exported("co_thang_vung", "kb", "KiB"),
             "count": metric("07", {"so_dong", "so_dong_xuat"}, dataset="co_thang_vung")
             or exported("co_thang_vung", "so_dong", "dong")},
        ]

    def metric_rows(self, stage, experiment, metric, search, page, size, view="raw"):
        rows = self.numbers()
        search = search.casefold().strip()
        filtered = [row for row in rows
                    if (not stage or row["giai_doan"] == stage)
                    and (not experiment or row["thi_nghiem"] == experiment)
                    and (not metric or row["chi_so"] == metric)
                    and (not search or search in self.metric_search_text(row))]
        groups = []
        ordered_rerun = experiment == "chay_lai_toan_bo"
        if view == "summary" or (experiment and metric):
            buckets = defaultdict(list)
            for row in reversed(filtered) if ordered_rerun else filtered:
                buckets[tuple(row[key] for key in METRIC_GROUP_FIELDS)].append(row["gia_tri"])
            for key, values in buckets.items():
                numeric_values = [value for value in values
                                  if isinstance(value, (int, float)) and not isinstance(value, bool)]
                group = dict(zip(METRIC_GROUP_FIELDS, key))
                group.update(mean=fmean(numeric_values) if numeric_values else None,
                             minimum=min(numeric_values, default=None),
                             maximum=max(numeric_values, default=None), count=len(values), latest=values[0])
                groups.append(group)
        chart = [group for group in groups if group["mean"] is not None] if experiment and metric else []
        if len(chart) > 25 or len({group["don_vi"] for group in chart}) > 1:
            chart = []
        if not ordered_rerun:
            chart.sort(key=lambda row: (row["nhan"], row["phuong_an"]))
        chart = [
            {**row, "name": " · ".join(filter(None, (row["nhan"], row["phuong_an"]))) or "Kết quả",
             "unit": row["don_vi"], "value": row["mean"], "n": row["count"]}
            for row in chart
        ]
        result = groups if view == "summary" else filtered
        return {"rows": result[(page - 1) * size:page * size], "total": len(result),
                "measurements": len(filtered), "chart": chart}

    @staticmethod
    def metric_search_text(row):
        labels = (METRIC_TERMS.get(row["chi_so"], ("",))[0],
                  OPTION_TERMS.get(row["phuong_an"], ("",))[0],
                  OPTION_TERMS.get(row["nhan"], ("",))[0])
        return " ".join((*labels, *(str(row.get(key, "")) for key in META_FIELDS))).casefold()

    def journal(self):
        docs = []
        for group in ("nhat-ky", "quyet-dinh"):
            for file in sorted((self.docs / group).glob("*.md")):
                if file.name.startswith("_"):
                    continue
                text = file.read_text(encoding="utf-8-sig")
                title = next((line[2:].strip() for line in text.splitlines() if line.startswith("# ")), file.stem)
                docs.append({"group": group, "name": file.name, "title": title,
                             "sections": [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]})
        return docs

    def journal_page(self, group, name):
        if group not in {"nhat-ky", "quyet-dinh"} or not re.fullmatch(r"[A-Za-z0-9_ .-]+\.md", name) or name.startswith("_"):
            raise FileNotFoundError
        path = safe_file(self.docs / group, name)
        return {"markdown": path.read_text(encoding="utf-8-sig")}


def mean(values):
    values = [value for value in values if value is not None]
    return fmean(values) if values else None


def column(dataset, *names, required=True):
    result = next((name for name in names if name in dataset.schema.names), None)
    if required and not result:
        raise KeyError(f"Thiếu cột {names[0]}")
    return result


def open_dataset(path):
    return ds.dataset(path, format="parquet", partitioning="hive", exclude_invalid_files=True, ignore_prefixes=[".", "_"])


def period_bounds(period):
    if len(period) == 10:
        start = date.fromisoformat(period)
        return start, date.fromordinal(start.toordinal() + 1)
    start = date.fromisoformat(period + "-01")
    stop = date(start.year + int(start.month == 12), start.month % 12 + 1, 1)
    return start, stop


def period_filter(dataset, day, period, start, stop):
    kind = dataset.schema.field(day).type
    if pa.types.is_date(kind):
        start, stop = pa.scalar(start, type=kind), pa.scalar(stop, type=kind)
    elif pa.types.is_timestamp(kind):
        start, stop = pc.cast(pa.scalar(start), kind), pc.cast(pa.scalar(stop), kind)
    else:
        start, stop = start.isoformat(), stop.isoformat()
    expr = (ds.field(day) >= start) & (ds.field(day) < stop)
    if "thang" in dataset.schema.names and day != "thang" and pa.types.is_string(dataset.schema.field("thang").type):
        expr &= ds.field("thang") == period[:7]
    if "year" in dataset.schema.names:
        kind = dataset.schema.field("year").type
        expr &= ds.field("year") == (int(period[:4]) if pa.types.is_integer(kind) else period[:4])
    return expr

