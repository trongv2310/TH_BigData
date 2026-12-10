"""Máy chủ cục bộ của dashboard. Chỉ phục vụ API và các tệp được cho phép."""
import argparse
import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from sources import Sources

APP = Path(__file__).resolve().parent
PROJECT = APP.parent
PERIOD = r"^\d{4}-\d{2}(-\d{2})?$"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
logger = logging.getLogger(__name__)


def create_app(sources=None):
    source = sources or Sources(PROJECT)
    api = FastAPI(title="Cột CO Việt Nam", docs_url=None, redoc_url=None, openapi_url=None)

    def result(get_data, *args):
        try:
            return get_data(*args)
        except (OSError, ValueError, KeyError) as error:
            logger.warning("Lỗi dữ liệu cho %s: %s", get_data.__name__, error)
            raise HTTPException(503, "Nguồn dữ liệu đang cập nhật hoặc sai định dạng.") from error

    @api.get("/api/overview")
    def overview():
        return result(source.overview)

    @api.get("/api/map/catalog")
    def catalog():
        return result(source.catalog)

    @api.get("/api/map/slice")
    def map_slice(period: str = Query(pattern=PERIOD), fires: bool = False):
        return result(source.map_slice, period, fires)

    @api.get("/api/map/cell/{lat}/{lon}")
    def map_cell(lat: int, lon: int):
        if not (0 <= lat < 152 and 0 <= lon < 74):
            raise HTTPException(422, "Ô nằm ngoài khung lưới.")
        return result(source.cell, lat, lon)

    @api.get("/api/map/boundary")
    def boundary():
        path = source.boundary()
        if not path:
            raise HTTPException(404, "Chưa có tệp đường biên.")
        return FileResponse(path, media_type="application/geo+json")

    @api.get("/api/trends")
    def trends():
        return result(source.trends)

    @api.get("/api/analysis/{topic}")
    def analysis(topic: str):
        if topic not in {"fire", "ml", "stream"}:
            raise HTTPException(404)
        return result(source.analysis, topic)

    @api.get("/api/metrics/catalog")
    def metric_catalog():
        return result(source.metric_catalog)

    @api.get("/api/metrics/rows")
    def metric_rows(
        stage: str = "", experiment: str = "", metric: str = "", search: str = "",
        page: int = Query(1, ge=1), size: int = Query(30, ge=1, le=200),
    ):
        return result(source.metric_rows, stage, experiment, metric, search[:150], page, size)

    @api.get("/api/journal")
    def journal():
        return result(source.journal)

    @api.get("/api/journal/{group}/{name}")
    def journal_page(group: str, name: str):
        try:
            return source.journal_page(group, name)
        except FileNotFoundError as error:
            raise HTTPException(404, "Không tìm thấy tài liệu.") from error

    @api.get("/media/{group}/{name}")
    def media(group: str, name: str):
        roots = {
            "hinh": source.docs / "hinh",
            "screenshots": source.docs / "screenshots",
            "export": source.data,
        }
        if group not in roots or Path(name).suffix.lower() not in IMAGE_SUFFIXES:
            raise HTTPException(404)
        root = roots[group].resolve()
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise HTTPException(404)
        return FileResponse(path)

    @api.get("/", include_in_schema=False)
    def home():
        return FileResponse(APP / "web" / "index.html")

    api.mount("/assets", StaticFiles(directory=APP / "web"), name="assets")
    return api


if __name__ == "__main__":
    import uvicorn

    parser = argparse.ArgumentParser(description="Chạy dashboard Cột CO Việt Nam")
    parser.add_argument("--port", type=int, default=8765)
    for flag in ("data", "metrics", "docs"):
        parser.add_argument(f"--{flag}", default=os.getenv(f"CO_APP_{flag.upper()}"), type=Path)
    options = parser.parse_args()
    uvicorn.run(create_app(Sources(PROJECT, options.data, options.metrics, options.docs)), host="127.0.0.1", port=options.port)

