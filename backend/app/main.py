"""ASGI入口、依赖装配与统一错误处理。"""

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from app.api.routes import router
from app.repositories.building_repository import RepositoryUnavailable, SQLiteBuildingRepository
from app.schemas import ErrorInfo, ErrorResponse, ValidationIssue
from app.services.growth_service import GrowthService, InvalidYear, MAX_YEAR, MIN_YEAR

ROOT = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)
YEAR_MESSAGE = f"年份必须是{MIN_YEAR}—{MAX_YEAR}之间的四位整数，且只能传入一次。"


def _error(status, code, message, details=None):
    body = ErrorResponse(error=ErrorInfo(code=code, message=message, details=details or []))
    return JSONResponse(status_code=status, content=body.model_dump(mode="json", by_alias=True))


def create_app(database_path: Path | None = None, map_directory: Path | None = None) -> FastAPI:
    application = FastAPI(
        title="STU East Coast Growth Map", version="0.4.0",
        description="汕头大学东海岸校区生长地图。年份范围2019—2026；2026沿用最近已知状态。"
        "未知完工年份保持null。建筑详情面板已移除，只提供时间轴、年份地图快照与健康检查。"
        "底图和几何使用图像局部坐标及Leaflet CRS.Simple，不是测绘轮廓。",
    )
    application.state.growth_service = GrowthService(SQLiteBuildingRepository(database_path if database_path is not None else ROOT / "data/campus.sqlite3"))
    application.state.map_directory = Path(map_directory if map_directory is not None else ROOT / "resources/maps").resolve()

    @application.exception_handler(InvalidYear)
    async def invalid_year(request: Request, exc: InvalidYear):
        return _error(422, "INVALID_YEAR", YEAR_MESSAGE)

    @application.exception_handler(RepositoryUnavailable)
    async def unavailable(request: Request, exc: RepositoryUnavailable):
        logger.error("Campus data or map unavailable", exc_info=exc)
        return _error(503, "SERVICE_UNAVAILABLE", "校园资料或地图暂不可用，请检查数据初始化和资源文件后重试。")

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        issues = [ValidationIssue(field=".".join(str(part) for part in error["loc"]), message="参数缺失或不符合接口要求。") for error in exc.errors()]
        year_error = any(error["loc"] == ("query", "year") for error in exc.errors())
        return _error(422, "INVALID_YEAR" if year_error else "VALIDATION_ERROR", YEAR_MESSAGE if year_error else "请求参数不符合接口要求。", issues)

    @application.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return _error(exc.status_code, "HTTP_ERROR", "请求路径、方法或资源不可用。")

    @application.exception_handler(Exception)
    async def internal_error(request: Request, exc: Exception):
        logger.error("Unexpected backend failure", exc_info=exc)
        return _error(500, "INTERNAL_ERROR", "服务处理请求时发生异常，请稍后重试或检查后端日志。")

    application.include_router(router)
    application.mount("/api/v1/assets", StaticFiles(directory=application.state.map_directory, check_dir=False), name="map-assets")
    return application


app = create_app()
