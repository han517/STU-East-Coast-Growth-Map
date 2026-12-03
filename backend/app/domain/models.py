"""与HTTP无关的建筑、状态事件和数据快照。"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, JsonValue


class BuildingStatus(StrEnum):
    PLANNED = "planned"
    UNDER_CONSTRUCTION = "under_construction"
    COMPLETED = "completed"
    NOT_BUILT = "not_built"
    UNKNOWN = "unknown"


class Geometry(BaseModel):
    """底图局部坐标中的多边形，不是WGS84经纬度。"""

    model_config = ConfigDict(frozen=True, strict=True)
    type: Literal["Polygon"]
    coordinates: list[list[list[float]]]


@dataclass(frozen=True)
class StatusEvent:
    """只记录能参与生命周期状态判定的建筑事件。"""

    id: str
    year: int
    event_type: str
    evidence_status: str
    scope: str
    source_refs: tuple[str, ...]
    note: str | None = None


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    url: str | None
    details: dict[str, JsonValue]


@dataclass(frozen=True)
class Building:
    id: str
    name: str
    official_name: str
    completion_year: int | None
    events: tuple[StatusEvent, ...]
    source_refs: tuple[str, ...]
    geometry: Geometry
    geometry_properties: dict[str, JsonValue]
    details: dict[str, JsonValue]


@dataclass(frozen=True)
class CampusDataset:
    buildings: tuple[Building, ...]
    sources: dict[str, Source]
    map_definition: dict[str, JsonValue]


@dataclass(frozen=True)
class StateAtYear:
    status: BuildingStatus
    reason: str
    source_refs: tuple[str, ...]
