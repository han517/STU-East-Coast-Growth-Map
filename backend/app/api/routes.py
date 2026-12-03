"""三个业务接口；状态规则由Growth Service提供。"""

import hashlib
import re
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.repositories.building_repository import RepositoryUnavailable
from app.schemas import BaseMap, BuildingSummary, ErrorResponse, HealthResponse, MapSnapshot, TimelinePoint
from app.services.growth_service import GrowthService, InvalidYear, MAX_YEAR, MIN_YEAR

router = APIRouter(prefix="/api/v1", tags=["growth"], responses={
    503: {"model": ErrorResponse, "description": "数据库或地图资源不可用。"},
    500: {"model": ErrorResponse, "description": "未预期的服务异常；响应不暴露内部细节。"},
})


def get_service(request: Request) -> GrowthService:
    return request.app.state.growth_service


Service = Annotated[GrowthService, Depends(get_service)]


def _check_image(manifest, directory: Path):
    try:
        image = (directory / manifest["image"]["file"]).resolve()
        if not image.is_relative_to(directory.resolve()):
            raise ValueError("image outside map directory")
        if hashlib.sha256(image.read_bytes()).hexdigest() != manifest["image"]["sha256"]:
            raise ValueError("map checksum mismatch")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RepositoryUnavailable("map image unavailable") from exc


def _base_map(manifest, directory):
    _check_image(manifest, directory)
    source, image = manifest["source"], manifest["image"]
    # 底图文件路径固定，内容变更时浏览器仍会按同一URL缓存旧图。
    # 在URL上附带内容哈希前缀作为版本，图片更新后URL随之变化，旧缓存自然失效。
    version = image["sha256"][:12]
    return BaseMap(
        map_id=manifest["mapId"], image_url=f"/api/v1/assets/{image['file']}?v={version}",
        width=image["width"], height=image["height"], sha256=image["sha256"],
        bounds=manifest["leafletBounds"], coordinate_system=manifest["coordinateSystem"],
        geometry_role=manifest["geometryRole"], is_surveyed=manifest["isSurveyed"],
        source_refs=[source["id"]], attribution=source["attribution"], license=source["license"],
        limitations=manifest["limitations"],
    )


@router.get("/timeline", response_model=list[TimelinePoint], summary="获取可选年份", operation_id="getTimeline")
def timeline(service: Service):
    return [TimelinePoint(year=p.year, label=f"{p.year}年" + ("（沿用最近已知状态）" if p.is_carry_forward else ""), event_count=p.event_count, is_carry_forward=p.is_carry_forward) for p in service.timeline()]


@router.get("/map", response_model=MapSnapshot, summary="获取年份地图快照", operation_id="getMapSnapshot", responses={422: {"model": ErrorResponse, "description": "缺少年份、格式不合法、重复或超出2019—2026。"}})
def map_snapshot(request: Request, service: Service, year: Annotated[int, Query(ge=MIN_YEAR, le=MAX_YEAR, description="四位整数年份2019—2026；2026年沿用最近已知状态。")]):
    raw = request.query_params.getlist("year")
    if len(raw) != 1 or not re.fullmatch(r"[0-9]{4}", raw[0]):
        raise InvalidYear("年份必须以四位整数提供，且只能传入一次。")
    snapshot = service.snapshot(year)
    buildings = []
    for building in snapshot.dataset.buildings:
        state = snapshot.states[building.id]
        buildings.append(BuildingSummary(
            id=building.id, name=building.name, completion_year=building.completion_year,
            status=state.status, geometry=building.geometry,
            label_coordinate=building.geometry_properties["labelCoordinate"],
            geometry_role=building.geometry_properties["geometryRole"], is_surveyed=building.geometry_properties["isSurveyed"],
        ))
    return MapSnapshot(year=year, is_carry_forward=snapshot.is_carry_forward,
        notice="本年超出事件资料覆盖年份，沿用最近已知状态，不表示本年新增核验。" if snapshot.is_carry_forward else None,
        base_map=_base_map(snapshot.dataset.map_definition, request.app.state.map_directory), buildings=buildings)


@router.get("/health", response_model=HealthResponse, summary="检查数据库及地图可用性", operation_id="getHealth")
def health(request: Request, service: Service):
    data = service.repository.load()
    _check_image(data.map_definition, request.app.state.map_directory)
    events = [e for owner in data.buildings for e in owner.events]
    return HealthResponse(status="ok", building_count=len(data.buildings), event_count=len(events), min_year=MIN_YEAR, max_year=MAX_YEAR, latest_evidence_year=max(e.year for e in events))
