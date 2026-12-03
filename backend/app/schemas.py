"""前后端共享契约；JSON统一使用camelCase。"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue
from pydantic.alias_generators import to_camel

from app.domain.models import BuildingStatus, Geometry


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


class TimelinePoint(ApiModel):
    year: int = Field(description="可选年份；首版范围2019—2026。")
    label: str
    event_count: int = Field(ge=0, description="当年建筑状态事件总数，不代表状态变化次数。")
    is_carry_forward: bool = Field(description="超出最近状态事件年份时为true；不表示新增实地核验。")


class CoordinateSystem(ApiModel):
    kind: Literal["image-local"]
    leaflet_crs: Literal["Simple"] = Field(alias="leafletCRS")
    axis_order: tuple[Literal["x"], Literal["y"]]
    origin: Literal["bottom-left"]
    x_direction: Literal["right"] = Field(alias="xDirection")
    y_direction: Literal["up"] = Field(alias="yDirection")
    unit: Literal["image-pixel"]


class BaseMap(ApiModel):
    map_id: str
    image_url: str = Field(description="与API同源的本地图片路径，可由Vite /api代理加载。")
    width: int
    height: int
    sha256: str
    bounds: list[list[float]] = Field(description="Leaflet坐标顺序：[[0,0],[height,width]]。")
    coordinate_system: CoordinateSystem
    geometry_role: Literal["schematic_click_area"]
    is_surveyed: Literal[False]
    source_refs: list[str]
    attribution: str
    license: str
    limitations: list[str]


class BuildingSummary(ApiModel):
    """地图生长所需的建筑摘要；建筑详情面板已移除，不再提供档案字段。"""

    id: str
    name: str
    completion_year: int | None = Field(description="已核验单体完工年份；null表示未知，不能从项目验收或营业推定。")
    status: BuildingStatus
    geometry: Geometry = Field(description="GeoJSON形状结构，局部像素[x,y]；不应按WGS84坐标加载。")
    label_coordinate: tuple[float, float]
    geometry_role: Literal["schematic_click_area"]
    is_surveyed: Literal[False]


class MapSnapshot(ApiModel):
    year: int
    is_carry_forward: bool
    notice: str | None
    base_map: BaseMap
    buildings: list[BuildingSummary]


class HealthResponse(ApiModel):
    status: Literal["ok"]
    building_count: int
    event_count: int
    min_year: int
    max_year: int
    latest_evidence_year: int


class ValidationIssue(ApiModel):
    field: str
    message: str


class ErrorInfo(ApiModel):
    code: Literal["INVALID_YEAR", "VALIDATION_ERROR", "SERVICE_UNAVAILABLE", "INTERNAL_ERROR", "HTTP_ERROR"]
    message: str
    details: list[ValidationIssue] = Field(default_factory=list)


class ErrorResponse(ApiModel):
    error: ErrorInfo
