"""按年份计算建筑状态，不将项目或运营证据提升为工程事实。"""

from collections import Counter
from dataclasses import dataclass
from typing import Protocol

from app.domain.models import Building, BuildingStatus, CampusDataset, StateAtYear

# 用户确认的首版范围；不随服务器日期自动扩展。
MIN_YEAR, MAX_YEAR = 2019, 2026


class InvalidYear(Exception):
    pass


class BuildingRepository(Protocol):
    def load(self) -> CampusDataset: ...


@dataclass(frozen=True)
class YearPoint:
    year: int
    event_count: int
    is_carry_forward: bool


@dataclass(frozen=True)
class YearSnapshot:
    year: int
    dataset: CampusDataset
    states: dict[str, StateAtYear]
    is_carry_forward: bool


def _event_state(event):
    if event.scope not in {"individual_building", "explicitly_named_building_group"}:
        return None
    if event.event_type == "building_planned" and event.evidence_status in {"reported_actual", "announced_plan"}:
        return BuildingStatus.PLANNED
    if event.evidence_status != "reported_actual":
        return None
    return {
        "construction_started": BuildingStatus.UNDER_CONSTRUCTION,
        "construction_completed": BuildingStatus.COMPLETED,
        "formal_completion_confirmed": BuildingStatus.COMPLETED,
    }.get(event.event_type)


def state_at_year(building: Building, year: int) -> StateAtYear:
    candidates = []
    completion_refs = tuple(building.details["completionSourceRefs"])
    if building.completion_year is not None and building.completion_year <= year:
        candidates.append((building.completion_year, BuildingStatus.COMPLETED, completion_refs))
    for event in building.events:
        state = _event_state(event)
        if event.year <= year and state is not None:
            candidates.append((event.year, state, event.source_refs))
    if not candidates:
        if building.completion_year is not None:
            return StateAtYear(BuildingStatus.NOT_BUILT, "早于已核验完工年份，表示尚未建成，不能据此确认是否开工。", completion_refs)
        return StateAtYear(BuildingStatus.UNKNOWN, "缺少可确定建筑生命周期状态的单体证据。", ())

    latest_year = max(item[0] for item in candidates)
    same_year = [item for item in candidates if item[0] == latest_year]
    # 计划规定：所选当年有建设中实况时优先；之后年份按已确认完工事实延续。
    priority = {BuildingStatus.PLANNED: 0, BuildingStatus.UNDER_CONSTRUCTION: 1, BuildingStatus.COMPLETED: 2}
    if latest_year == year:
        priority[BuildingStatus.UNDER_CONSTRUCTION] = 3
    chosen = max(same_year, key=lambda item: priority[item[1]])[1]
    refs = tuple(sorted({ref for _, state, sources in same_year if state == chosen for ref in sources}))
    reason = {
        BuildingStatus.PLANNED: "依据明确针对该建筑的规划事件，后续无新的生命周期证据。",
        BuildingStatus.UNDER_CONSTRUCTION: "依据明确针对该建筑的施工实况，延续至下一条已核验生命周期事件。",
        BuildingStatus.COMPLETED: "依据已核验的建筑完工年份或明确点名的完工事件。",
    }[chosen]
    return StateAtYear(chosen, reason, refs)


class GrowthService:
    def __init__(self, repository: BuildingRepository):
        self.repository = repository

    @staticmethod
    def _counts(data):
        return Counter(e.year for owner in data.buildings for e in owner.events)

    def timeline(self) -> list[YearPoint]:
        counts = self._counts(self.repository.load())
        # 时间轴固定覆盖用户确认的整个区间，缺少事件的年份事件数记为0。
        years = list(range(MIN_YEAR, MAX_YEAR + 1))
        latest_evidence = max(counts)
        return [YearPoint(year, counts.get(year, 0), year > latest_evidence) for year in years]

    def snapshot(self, year: int) -> YearSnapshot:
        if type(year) is not int or not MIN_YEAR <= year <= MAX_YEAR:
            raise InvalidYear(f"年份必须是{MIN_YEAR}—{MAX_YEAR}之间的整数。")
        data = self.repository.load()
        latest_evidence = max(self._counts(data))
        return YearSnapshot(year, data, {b.id: state_at_year(b, year) for b in data.buildings}, year > latest_evidence)
