"""校验本项目本地图片坐标，不进行经纬度或建筑状态推算。"""

import math


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def _on_segment(a, b, p):
    return abs(_cross(a,b,p)) < 1e-9 and min(a[0],b[0]) <= p[0] <= max(a[0],b[0]) and min(a[1],b[1]) <= p[1] <= max(a[1],b[1])


def _intersects(a, b, c, d):
    return (_cross(a,b,c)*_cross(a,b,d) < 0 and _cross(c,d,a)*_cross(c,d,b) < 0) or any((
        _on_segment(a,b,c), _on_segment(a,b,d), _on_segment(c,d,a), _on_segment(c,d,b)))


def _inside(point, ring):
    inside = False
    x,y = point
    for a,b in zip(ring,ring[1:]):
        if _on_segment(a,b,point):
            return True
        if (a[1] > y) != (b[1] > y) and x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:
            inside = not inside
    return inside


def validate_geometry(collection, manifest, buildings):
    """拒绝错误坐标系、错配ID、越界、开环、自交及图外标注。"""
    expected_system = {"kind":"image-local", "leafletCRS":"Simple", "axisOrder":["x","y"],
                       "origin":"bottom-left", "xDirection":"right", "yDirection":"up", "unit":"image-pixel"}
    def require(condition, detail):
        if not condition:
            raise ValueError(f"geometry: {detail}")
    require(collection.get("type") == "FeatureCollection", "expected FeatureCollection")
    require(collection.get("coordinateSystem") == manifest.get("coordinateSystem") == expected_system, "wrong coordinate system")
    require(collection.get("mapId") == manifest["mapId"], "map id mismatch")
    features = collection.get("features", [])
    require(isinstance(features,list), "features must be a list")
    require(all(isinstance(f,dict) and f.get("type") == "Feature" for f in features), "collection members must be Features")
    ids = [f.get("id") for f in features]
    require(all(isinstance(i,str) for i in ids), "feature ids must be strings")
    expected = {b["id"]: b["name"] for b in buildings}
    require(len(ids) == len(set(ids)) == len(expected) and set(ids) == set(expected), "feature ids do not match buildings")
    width,height = manifest["image"]["width"],manifest["image"]["height"]
    def position(p):
        return isinstance(p,list) and len(p) == 2 and all(type(n) in (int,float) and math.isfinite(n) for n in p) and 0 <= p[0] <= width and 0 <= p[1] <= height
    for feature in features:
        props = feature.get("properties", {})
        require(props.get("buildingId") == feature["id"] and props.get("name") == expected[feature["id"]], "feature identity mismatch")
        require(props.get("geometryRole") == "schematic_click_area" and props.get("isSurveyed") is False, "schematic precision must be explicit")
        require(props.get("sourceRefs") == [manifest["source"]["id"]], "map source mismatch")
        geometry = feature.get("geometry", {})
        require(geometry.get("type") == "Polygon", "expected Polygon")
        rings = geometry.get("coordinates", [])
        require(isinstance(rings,list) and len(rings) == 1, "expected one exterior ring")
        ring = rings[0]
        require(isinstance(ring,list) and len(ring) >= 4 and all(position(p) for p in ring), "invalid or out-of-bounds positions")
        require(ring[0] == ring[-1] and len({tuple(p) for p in ring[:-1]}) == len(ring)-1, "ring is open or repeats a vertex")
        area2 = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ring,ring[1:]))
        require(area2 > 0, "ring must have positive area and counterclockwise winding")
        edges = list(zip(ring,ring[1:]))
        for i,(a,b) in enumerate(edges):
            for j,(c,d) in enumerate(edges):
                if j > i+1 and not (i == 0 and j == len(edges)-1):
                    require(not _intersects(a,b,c,d), "ring self-intersects")
        label = props.get("labelCoordinate")
        require(position(label) and _inside(label,ring), "label is outside its click area")
