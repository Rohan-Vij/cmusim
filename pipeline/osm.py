"""OSM JSON -> shapely geometries in the local frame, plus tag parsing helpers."""
import json
import re

from shapely.geometry import LineString, MultiPolygon, Polygon
from shapely.ops import linemerge, polygonize, unary_union

from config import OSM_RAW, to_local


class OsmData:
    def __init__(self, path=OSM_RAW):
        data = json.loads(path.read_text())
        self.nodes, self.ways, self.rels = {}, {}, {}
        for e in data["elements"]:
            if e["type"] == "node":
                self.nodes[e["id"]] = e
            elif e["type"] == "way":
                self.ways[e["id"]] = e
            else:
                self.rels[e["id"]] = e
        self._xy = {}

    def xy(self, nid):
        if nid not in self._xy:
            n = self.nodes.get(nid)
            self._xy[nid] = None if n is None else to_local(n["lon"], n["lat"])
        return self._xy[nid]

    def way_coords(self, way):
        pts = [self.xy(n) for n in way["nodes"]]
        if any(p is None for p in pts):
            return None  # incomplete way (outside the downloaded box)
        return pts

    def way_polygon(self, way):
        pts = self.way_coords(way)
        if not pts or len(pts) < 4 or way["nodes"][0] != way["nodes"][-1]:
            return None
        poly = Polygon(pts)
        if not poly.is_valid:
            poly = poly.buffer(0)
        return poly if not poly.is_empty else None

    def way_line(self, way):
        pts = self.way_coords(way)
        return LineString(pts) if pts and len(pts) >= 2 else None

    def relation_polygon(self, rel, _depth=0):
        """Assemble a multipolygon relation (outer/inner member ways) into (Multi)Polygon.
        Member relations (e.g. 'Gates and Hillman Centers' containing the Gates relation) are
        assembled recursively and unioned in as outer area."""
        outers, inners, nested = [], [], []
        for m in rel.get("members", []):
            if m["type"] == "relation" and m["ref"] in self.rels and _depth < 4:
                g = self.relation_polygon(self.rels[m["ref"]], _depth + 1)
                if g is not None:
                    nested.append(g)
                continue
            if m["type"] != "way" or m["ref"] not in self.ways:
                continue
            line = self.way_line(self.ways[m["ref"]])
            if line is None:
                return None
            (inners if m.get("role") == "inner" else outers).append(line)
        if not outers and not nested:
            return None
        outer_polys = list(polygonize(linemerge(outers))) if outers else []
        if not outer_polys and not nested:
            return None
        geom = unary_union(outer_polys + nested)
        if inners:
            holes = unary_union(list(polygonize(linemerge(inners))))
            geom = geom.difference(holes)
        if not geom.is_valid:
            geom = geom.buffer(0)
        return None if geom.is_empty else geom


def polygons_of(geom):
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)]


_FT = 0.3048


def parse_length(v):
    """'12', '12 m', '12.5m', "40'", "40'6\"", '40 ft' -> metres (or None)."""
    if v is None:
        return None
    s = str(v).strip().lower().replace(",", ".")
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*'\s*(?:(\d+(?:\.\d+)?)\s*\")?", s)
    if m:
        return float(m.group(1)) * _FT + float(m.group(2) or 0) * 0.0254
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(m|meters?|metres?|ft|feet)?", s)
    if not m:
        return None
    val = float(m.group(1))
    return val * _FT if m.group(2) in ("ft", "feet") else val


def parse_number(v):
    try:
        return float(str(v).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None


_CARDINAL = {d: i * 22.5 for i, d in enumerate(
    "N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split())}


def parse_direction(v):
    """roof:direction -> compass degrees (0 = north, clockwise) or None."""
    if v is None:
        return None
    s = str(v).strip().upper()
    if s in _CARDINAL:
        return _CARDINAL[s]
    n = parse_number(s)
    return None if n is None else n % 360
