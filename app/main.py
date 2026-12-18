"""Máy chủ cục bộ của dashboard. Chỉ phục vụ API và các tệp được cho phép."""
import argparse
import asyncio
import json
import logging
import os
import queue
import re
import threading
from pathlib import Path

from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, JSONResponse, StreamingResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from sources import Sources, clean, period_bounds
from tro_ly import MODELS, Assistant

APP = Path(__file__).resolve().parent
PROJECT = APP.parent
PERIOD = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
logger = logging.getLogger(__name__)


class FreshStaticFiles(StaticFiles):
    """Tệp tĩnh của app: trình duyệt luôn hỏi lại máy chủ (ETag vẫn cho trả 304), để không giữ app.js cũ sau khi sửa."""

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers["Cache-Control"] = "no-cache"
        return response


def create_app(sources=None, assistant=None):
    source = sources or Sources(PROJECT)
    helper = assistant or Assistant(PROJECT, source.docs)

    def result(get_data, *args):
        try:
            return JSONResponse(clean(get_data(*args)))
        except FileNotFoundError as error:
            raise HTTPException(404, "Không tìm thấy tài liệu.") from error
        except (OSError, ValueError, KeyError) as error:
            logger.warning("Lỗi dữ liệu cho %s: %s", get_data.__name__, error)
            raise HTTPException(503, "Nguồn dữ liệu đang cập nhật hoặc sai định dạng.") from error

    def overview(request):
        return result(source.overview)

    def catalog(request):
        return result(source.catalog)

    def map_slice(request):
        period = request.query_params.get("period", "")
        fires = request.query_params.get("fires", "false").lower()
        try:
            if not PERIOD.fullmatch(period) or fires not in {"true", "false", "1", "0"}:
                raise ValueError
            period_bounds(period)
        except (ValueError, OverflowError) as error:
            raise HTTPException(422, "Mốc ngày/tháng hoặc lớp điểm cháy không hợp lệ.") from error
        return result(source.map_slice, period, fires in {"true", "1"})

    def map_cell(request):
        lat, lon = request.path_params["lat"], request.path_params["lon"]
        if not (0 <= lat < 152 and 0 <= lon < 74):
            raise HTTPException(422, "Ô nằm ngoài khung lưới.")
        return result(source.cell, lat, lon)

    def boundary(request):
        path = source.boundary()
        if not path:
            raise HTTPException(404, "Chưa có tệp đường biên.")
        return FileResponse(path, media_type="application/geo+json")

    def trends(request):
        return result(source.trends)

    def analysis(request):
        topic = request.path_params["topic"]
        if topic not in {"fire", "ml", "stream"}:
            raise HTTPException(404)
        return result(source.analysis, topic)

    def anomalies(request):
        day = request.query_params.get("day", "")
        try:
            if len(day) != 10 or not PERIOD.fullmatch(day):
                raise ValueError
            period_bounds(day)
        except (ValueError, OverflowError) as error:
            raise HTTPException(422, "Ngày không hợp lệ.") from error
        return result(source.anomalies_on, day)

    def nrt(request):
        return result(source.nrt)

    def nrt_map(request):
        params = request.query_params
        orbit, day = params.get("orbit", ""), params.get("day", "")
        fires = params.get("fires", "false").lower()
        try:
            if fires not in {"true", "false", "1", "0"} or (orbit and not orbit.isdigit()) or (orbit and day):
                raise ValueError
            if day:
                if len(day) != 10 or not PERIOD.fullmatch(day):
                    raise ValueError
                period_bounds(day)
        except (ValueError, OverflowError) as error:
            raise HTTPException(422, "Lượt bay hoặc ngày không hợp lệ.") from error
        return result(source.nrt_map, int(orbit) if orbit else None, day or None, fires in {"true", "1"})

    def forecast(request):
        return result(source.forecast)

    def forecast_map(request):
        horizon = request.query_params.get("h", "1")
        if horizon not in {"1", "2", "3"}:
            raise HTTPException(422, "Tầm dự báo chỉ nhận 1, 2 hoặc 3 ngày.")
        return result(source.forecast_map, int(horizon))

    def metric_catalog(request):
        return result(source.metric_catalog)

    def metric_rows(request):
        params = request.query_params
        try:
            page, size = int(params.get("page", 1)), int(params.get("size", 30))
            view = params.get("view", "raw")
            if not (page >= 1 and 1 <= size <= 200 and view in {"raw", "summary"}):
                raise ValueError
        except ValueError as error:
            raise HTTPException(422, "Trang hoặc số dòng trên trang không hợp lệ.") from error
        return result(source.metric_rows, params.get("stage", ""), params.get("experiment", ""),
                      params.get("metric", ""), params.get("search", "")[:150], page, size, view)

    def journal(request):
        return result(source.journal)

    def journal_page(request):
        return result(source.journal_page, request.path_params["group"], request.path_params["name"])

    def media(request):
        group, name = request.path_params["group"], request.path_params["name"]
        roots = {"hinh": source.docs / "hinh", "screenshots": source.docs / "screenshots", "export": source.data}
        if group not in roots or Path(name).suffix.lower() not in IMAGE_SUFFIXES:
            raise HTTPException(404)
        root = roots[group].resolve()
        path = (root / name).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise HTTPException(404)
        return FileResponse(path)

    def assistant_status(request):
        return JSONResponse(helper.status())

    async def assistant_ask(request):
        try:
            body = await request.json()
            question = str(body.get("question") or "").strip()
            if not (isinstance(body, dict) and 0 < len(question) <= 1000 and body.get("model", "haiku") in MODELS):
                raise ValueError
            item, history = body.get("item"), body.get("history") or []
            if (item is not None and not isinstance(item, dict)) or not isinstance(history, list):
                raise ValueError
        except (ValueError, TypeError, AttributeError) as error:
            raise HTTPException(422, "Câu hỏi trống, quá 1.000 ký tự hoặc model không hợp lệ.") from error
        state = helper.status()
        if not state["bat"]:
            raise HTTPException(503, state["ly_do"])
        if not helper.try_slot():
            raise HTTPException(429, "Đang có 2 câu hỏi chạy, chờ một chút rồi hỏi lại.")
        ask = {"question": question, "model": body.get("model", "haiku"), "screen": str(body.get("screen") or "")[:40],
               "screen_title": str(body.get("screen_title") or "")[:80], "screen_numbers": str(body.get("screen_numbers") or "")[:2000],
               "item": item, "history": history[-6:]}
        stop, events = threading.Event(), queue.Queue()

        def work():
            # chạy hết trong luồng riêng: tự trả chỗ, tắt tiến trình CLI và ghi log kể cả khi trình duyệt ngắt
            try:
                for event in helper.ask(ask, stop):
                    events.put(event)
            finally:
                events.put(None)

        threading.Thread(target=work, daemon=True).start()

        async def stream():
            try:
                while True:
                    try:
                        event = events.get_nowait()
                    except queue.Empty:
                        await asyncio.sleep(0.05)
                        continue
                    if event is None:
                        break
                    yield "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"
            finally:
                stop.set()

        return StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    def home(request):
        return FileResponse(APP / "web" / "index.html", headers={"Cache-Control": "no-cache"})

    def http_error(request, error):
        return JSONResponse({"detail": error.detail}, status_code=error.status_code)

    return Starlette(routes=[
        Route("/", home),
        Route("/api/overview", overview),
        Route("/api/map/catalog", catalog),
        Route("/api/map/slice", map_slice),
        Route("/api/map/cell/{lat:int}/{lon:int}", map_cell),
        Route("/api/map/boundary", boundary),
        Route("/api/trends", trends),
        Route("/api/analysis/{topic}", analysis),
        Route("/api/analysis/ml/anomalies", anomalies),
        Route("/api/stream/nrt", nrt),
        Route("/api/stream/nrt/map", nrt_map),
        Route("/api/forecast", forecast),
        Route("/api/forecast/map", forecast_map),
        Route("/api/metrics/catalog", metric_catalog),
        Route("/api/metrics/rows", metric_rows),
        Route("/api/journal", journal),
        Route("/api/journal/{group}/{name}", journal_page),
        Route("/api/tro-ly", assistant_status),
        Route("/api/tro-ly/hoi", assistant_ask, methods=["POST"]),
        Route("/media/{group}/{name}", media),
        Mount("/assets", FreshStaticFiles(directory=APP / "web")),
    ], exception_handlers={HTTPException: http_error})


if __name__ == "__main__":
    import uvicorn

    parser = argparse.ArgumentParser(description="Chạy dashboard Cột CO Việt Nam")
    parser.add_argument("--port", type=int, default=8765)
    for flag in ("data", "metrics", "docs"):
        parser.add_argument(f"--{flag}", default=os.getenv(f"CO_APP_{flag.upper()}"), type=Path)
    options = parser.parse_args()
    uvicorn.run(create_app(Sources(PROJECT, options.data, options.metrics, options.docs)), host="127.0.0.1", port=options.port)

