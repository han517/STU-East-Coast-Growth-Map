"""将经核验的研究资料和本地地图作为一个事务快照导入SQLite。"""

import argparse
import hashlib
import json
import os
import sqlite3
import struct
from pathlib import Path

from .map_validation import validate_geometry

APPLICATION_ID = 0x53545547
SCHEMA_VERSION = 2


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _source_refs(value):
    refs = set()
    if isinstance(value, dict):
        for key,item in value.items():
            if key == "sourceRefs" or key.endswith("SourceRefs"):
                if not isinstance(item,list) or not all(isinstance(ref,str) for ref in item):
                    raise ValueError("source references must be a list of IDs")
                refs.update(item)
            elif key == "selectionSourceRef":
                refs.add(item)
            refs.update(_source_refs(item))
    elif isinstance(value,list):
        for item in value:
            refs.update(_source_refs(item))
    return refs


def _load_bundle(root):
    maps = root / "resources/maps"
    paths = [root/"data/research/buildings.json", root/"data/research/sources.json", maps/"map.json"]
    buffers = [p.read_bytes() for p in paths]
    data,registry,manifest = [json.loads(buffer) for buffer in buffers]
    geometry_path = (maps / manifest["geometryFile"]).resolve()
    image_path = (maps / manifest["image"]["file"]).resolve()
    if maps.resolve() not in geometry_path.parents or maps.resolve() not in image_path.parents:
        raise ValueError("image and geometry paths must remain inside resources/maps")
    geometry_buffer = geometry_path.read_bytes()
    geometry = json.loads(geometry_buffer)
    image = image_path.read_bytes()
    if image[:8] != b"\x89PNG\r\n\x1a\n" or len(image) < 24 or hashlib.sha256(image).hexdigest() != manifest["image"]["sha256"]:
        raise ValueError("image signature or checksum mismatch")
    if struct.unpack(">II",image[16:24]) != (manifest["image"]["width"],manifest["image"]["height"]):
        raise ValueError("image dimensions mismatch")
    if manifest["leafletBounds"] != [[0,0],[manifest["image"]["height"],manifest["image"]["width"]]]:
        raise ValueError("geometry: image bounds mismatch")
    buildings = data["buildings"]
    sources = registry["sources"] + [manifest["source"]]
    for label,items in (("buildings",buildings),("sources",sources)):
        ids = [item["id"] for item in items]
        if not all(isinstance(i,str) and i for i in ids) or len(ids) != len(set(ids)):
            raise ValueError(f"duplicate or missing {label} IDs")
    if data["recordCount"] != len(buildings) or data["timePrecision"] != "year":
        raise ValueError("building count or year precision mismatch")
    source_ids = {s["id"] for s in sources}
    refs = _source_refs(data) | _source_refs(geometry)
    if not refs <= source_ids:
        raise ValueError(f"unknown source IDs: {sorted(refs-source_ids)}")
    for building in buildings:
        year = building["completionYear"]
        if year is not None and (type(year) is not int or not 1 <= year <= 9999):
            raise ValueError("invalid completion year")
    for building in buildings:
        for event in building["events"]:
            if type(event["year"]) is not int or not 1 <= event["year"] <= 9999:
                raise ValueError("invalid event year")
            if not event["sourceRefs"] or not event["type"] or not event["evidenceStatus"] or not event["scope"]:
                raise ValueError("event evidence is incomplete")
    validate_geometry(geometry,manifest,buildings)
    digest = hashlib.sha256()
    for buffer in buffers + [geometry_buffer]:
        digest.update(buffer)
    registry_metadata = {key:value for key,value in registry.items() if key != "sources"}
    return data,sources,manifest,geometry,digest.hexdigest(),registry_metadata


def _events(con, building):
    for index,event in enumerate(building["events"]):
        event_id = f"{building['id']}:event:{index}"
        con.execute("INSERT INTO events VALUES (?,?,?,?,?,?,?)", (
            event_id, building["id"], event["year"], event["type"], event["evidenceStatus"], event["scope"], _json(event)))
        con.executemany("INSERT INTO event_sources VALUES (?,?)",[(event_id,ref) for ref in set(event["sourceRefs"])])


def seed_database(root: Path, output: Path) -> dict:
    """验证输入后更新本项目数据库；不覆盖其他数据库，失败回滚整个数据快照。"""
    data,sources,manifest,geometry,digest,registry_metadata = _load_bundle(Path(root).resolve())
    output = Path(output).resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    created_identity = None
    try:
        fd = os.open(output,os.O_CREAT | os.O_EXCL | os.O_RDWR,0o600)
    except FileExistsError:
        pass
    else:
        try:
            stat = os.fstat(fd)
            created_identity = (stat.st_dev,stat.st_ino)
        finally:
            os.close(fd)
    con = None
    try:
        con = sqlite3.connect(output)
        con.execute("PRAGMA foreign_keys=ON")
        if created_identity is None:
            if con.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID or con.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
                raise ValueError("unrecognized database; choose a new output path")
        with con:
            con.execute("BEGIN IMMEDIATE")
            if created_identity is not None:
                # Fixed internal DDL has no semicolons inside literals. Avoid
                # executescript(), which would commit before the seed rows.
                for statement in Path(__file__).with_name("seed_schema.sql").read_text(encoding="utf-8").split(";"):
                    if statement.strip():
                        con.execute(statement)
                con.execute(f"PRAGMA application_id={APPLICATION_ID}")
                con.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            for table in ("event_sources","events","building_sources","building_geometries","map_assets","buildings","sources","metadata"):
                con.execute(f"DELETE FROM {table}")
            for source in sources:
                con.execute("INSERT INTO sources VALUES (?,?,?,?)",(source["id"],source["title"],source.get("url"),_json(source)))
            for building in data["buildings"]:
                con.execute("INSERT INTO buildings VALUES (?,?,?,?,?)",(building["id"],building["name"],building["officialName"],building["completionYear"],_json(building)))
                con.executemany("INSERT INTO building_sources VALUES (?,?)",[(building["id"],ref) for ref in sorted(_source_refs(building))])
                _events(con,building)
            con.execute("INSERT INTO map_assets VALUES (?,?,?)",(manifest["mapId"],manifest["source"]["id"],_json(manifest)))
            for feature in geometry["features"]:
                con.execute("INSERT INTO building_geometries VALUES (?,?,?,?)",(feature["id"],manifest["mapId"],_json(feature["geometry"]),_json(feature["properties"])))
            con.executemany("INSERT INTO metadata VALUES (?,?)",[("seed_digest",digest),("schema_version",str(SCHEMA_VERSION)),("source_registry_metadata",_json(registry_metadata)),("research_metadata",_json({k:v for k,v in data.items() if k != "buildings"}))])
            if con.execute("PRAGMA foreign_key_check").fetchall() or con.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise sqlite3.IntegrityError("seed integrity check failed")
        return {name:con.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for name,table in (
            ("buildings","buildings"),("sources","sources"),("events","events"),("geometries","building_geometries"))}
    except BaseException:
        if con is not None:
            con.close()
            con = None
        # Remove only the file exclusively created by this call. A pre-existing
        # or subsequently replaced file never belongs to this cleanup.
        if created_identity is not None and output.exists():
            stat = output.stat()
            if (stat.st_dev,stat.st_ino) == created_identity:
                output.unlink()
        raise
    finally:
        if con is not None:
            con.close()


def main():
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Import reviewed campus data and schematic map into SQLite")
    parser.add_argument("--database",type=Path,default=root/"data/campus.sqlite3")
    args = parser.parse_args()
    try:
        result = seed_database(root,args.database)
    except (ValueError,sqlite3.Error) as exc:
        parser.exit(1,f"Import failed: {exc}\n")
    print(json.dumps({"database":str(args.database.resolve()),**result},ensure_ascii=False))


if __name__ == "__main__":
    main()
