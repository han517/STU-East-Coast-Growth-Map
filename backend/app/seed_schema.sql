CREATE TABLE metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE sources (id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT, payload_json TEXT NOT NULL CHECK(json_valid(payload_json)));
CREATE TABLE buildings (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, official_name TEXT NOT NULL,
    completion_year INTEGER CHECK(completion_year IS NULL OR (typeof(completion_year)='integer' AND completion_year BETWEEN 1 AND 9999)),
    payload_json TEXT NOT NULL CHECK(json_valid(payload_json))
);
CREATE TABLE building_sources (building_id TEXT REFERENCES buildings(id), source_id TEXT REFERENCES sources(id), PRIMARY KEY(building_id,source_id));
CREATE TABLE events (
    id TEXT PRIMARY KEY, building_id TEXT NOT NULL REFERENCES buildings(id),
    year INTEGER NOT NULL CHECK(typeof(year)='integer' AND year BETWEEN 1 AND 9999),
    event_type TEXT NOT NULL, evidence_status TEXT NOT NULL, scope TEXT NOT NULL,
    payload_json TEXT NOT NULL CHECK(json_valid(payload_json))
);
CREATE TABLE event_sources (event_id TEXT REFERENCES events(id), source_id TEXT REFERENCES sources(id), PRIMARY KEY(event_id,source_id));
CREATE TABLE map_assets (id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES sources(id), definition_json TEXT NOT NULL CHECK(json_valid(definition_json)));
CREATE TABLE building_geometries (
    building_id TEXT PRIMARY KEY REFERENCES buildings(id), map_id TEXT NOT NULL REFERENCES map_assets(id),
    geometry_json TEXT NOT NULL CHECK(json_valid(geometry_json)),
    properties_json TEXT NOT NULL CHECK(json_valid(properties_json))
);
CREATE INDEX events_building_year ON events(building_id,year);
