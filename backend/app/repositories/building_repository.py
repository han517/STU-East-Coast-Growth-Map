"""只读SQLite Repository；每次调用取得一个完整、未缓存的数据快照。"""

import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path

from pydantic import ValidationError

from app.domain.models import Building, CampusDataset, Geometry, Source, StatusEvent
from app.map_validation import validate_geometry
from app.seed import APPLICATION_ID, SCHEMA_VERSION, _source_refs


class RepositoryUnavailable(Exception):
    """数据库缺失、损坏或不符合本项目的数据契约。"""


def _object(value):
    result = json.loads(value)
    if not isinstance(result, dict):
        raise ValueError("expected a JSON object")
    return result


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _links(con, table, owner):
    grouped = defaultdict(list)
    for row in con.execute(f"SELECT {owner}, source_id FROM {table} ORDER BY source_id"):
        grouped[row[0]].append(row[1])
    return grouped


def _check_owner_events(owner, raw, events, payloads):
    expected = {f"{owner}:event:{index}": event for index, event in enumerate(raw["events"])}
    _require(set(expected) == {event.id for event in events}, "owner events incomplete")
    _require(all(payloads[event_id] == event for event_id, event in expected.items()), "owner events mismatch")


class SQLiteBuildingRepository:
    def __init__(self, database_path: Path):
        self.database_path = Path(database_path).resolve()

    def load(self) -> CampusDataset:
        try:
            # mode=ro确保错误路径不会被sqlite3静默创建为空库。
            with closing(sqlite3.connect(self.database_path.as_uri() + "?mode=ro", uri=True, timeout=2)) as con:
                con.row_factory = sqlite3.Row
                con.execute("BEGIN")
                _require(con.execute("PRAGMA application_id").fetchone()[0] == APPLICATION_ID, "wrong application")
                _require(con.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION, "unsupported schema")
                _require(not con.execute("PRAGMA foreign_key_check").fetchall(), "broken references")
                return self._read(con)
        except (sqlite3.Error, OSError, ValueError, TypeError, KeyError, IndexError, ValidationError) as exc:
            raise RepositoryUnavailable("campus data unavailable") from exc

    def _read(self, con) -> CampusDataset:
        sources = {}
        for row in con.execute("SELECT * FROM sources ORDER BY id"):
            raw = _object(row["payload_json"])
            _require(raw["id"] == row["id"] and raw["title"] == row["title"] and raw.get("url") == row["url"], "source mismatch")
            sources[row["id"]] = Source(row["id"], row["title"], row["url"], raw)

        event_refs = _links(con, "event_sources", "event_id")
        building_events = defaultdict(list)
        event_payloads = {}
        for row in con.execute("SELECT * FROM events ORDER BY year, id"):
            raw = _object(row["payload_json"])
            event_payloads[row["id"]] = raw
            for raw_key, column in (("year", "year"), ("type", "event_type"), ("evidenceStatus", "evidence_status"), ("scope", "scope")):
                _require(raw[raw_key] == row[column], "event mismatch")
            _require(set(raw["sourceRefs"]) == set(event_refs[row["id"]]) and bool(raw["sourceRefs"]), "event evidence missing")
            event = StatusEvent(row["id"], row["year"], row["event_type"], row["evidence_status"], row["scope"], tuple(raw["sourceRefs"]), raw.get("note"))
            building_events[row["building_id"]].append(event)

        maps = con.execute("SELECT * FROM map_assets").fetchall()
        _require(len(maps) == 1, "expected one campus map")
        manifest = _object(maps[0]["definition_json"])
        _require(manifest["mapId"] == maps[0]["id"] and manifest["source"]["id"] == maps[0]["source_id"], "map mismatch")
        geometries = {row["building_id"]: row for row in con.execute("SELECT * FROM building_geometries")}
        building_refs = _links(con, "building_sources", "building_id")

        buildings, features = [], []
        for row in con.execute("SELECT * FROM buildings ORDER BY rowid"):
            raw = _object(row["payload_json"])
            for raw_key, column in (("id", "id"), ("name", "name"), ("officialName", "official_name"), ("completionYear", "completion_year")):
                _require(raw[raw_key] == row[column], "building mismatch")
            _require(_source_refs(raw) == set(building_refs[row["id"]]), "building sources mismatch")
            _check_owner_events(row["id"], raw, building_events[row["id"]], event_payloads)
            geo = geometries[row["id"]]
            _require(geo["map_id"] == manifest["mapId"], "geometry map mismatch")
            geometry, properties = _object(geo["geometry_json"]), _object(geo["properties_json"])
            features.append({"type": "Feature", "id": row["id"], "geometry": geometry, "properties": properties})
            buildings.append(Building(row["id"], row["name"], row["official_name"], row["completion_year"], tuple(building_events[row["id"]]), tuple(building_refs[row["id"]]), Geometry.model_validate(geometry), properties, raw))
        _require(bool(buildings) and len(geometries) == len(buildings), "incomplete campus dataset")
        validate_geometry({"type": "FeatureCollection", "mapId": manifest["mapId"], "coordinateSystem": manifest["coordinateSystem"], "features": features}, manifest, [b.details for b in buildings])
        return CampusDataset(tuple(buildings), sources, manifest)
