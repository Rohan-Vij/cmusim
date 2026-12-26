"""Scraps of bare ground in the walks: strips and wedges where two pavings, or a paving and its kerb, do not quite meet.

Area specs draw their walks by hand and stop at the area's boundary; the generated sidewalks (sidewalks.py) and campus
walks run beside and between them, and a kerb can move after a spec was drawn. What is left between is bare ground, which
the app draws as lawn. build_landscape.py paves it like the walk it touches most (surfaces `walk_scraps:<n>`, under every
spec surface):

  thin       open ground narrower than THIN with paving or road on both sides
  kerb       a leftover at a kerb of up to KERB_AREA, enclosed by paving and road: a break in the walk
  corner     a leftover between walks of up to CORNER_AREA

A strip with a spec's lawn or bed along it, and a long even one wider than VERGE[0] (a grass verge), are no scraps.
Planting and lawns of the specs, tree lawns of the street sidewalks, stairs, buildings and a ring round every trunk stay as
they are, and so do the verges and islands in KEEP. Only what the ground is painted with changes.

  uv run python walk_scraps.py         count what is left in the built data (audit), the largest first
"""
import json
import math

import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import ground_model as gm
import rasters
from config import OUT

THIN, KERB_AREA, CORNER_AREA, CORNER_WIDTH = 0.70, 25.0, 3.0, 0.8
SHARE = 0.6        # of a scrap's outline on paving or road
GREEN = 0.25       # most of its outline that may lie on a spec's planting
VERGE = (0.35, 8.0)    # mean width and length (m) from which a thin strip is a verge
TRUNK = 0.6        # bare ground kept round a trunk (m)
LAP = 0.06         # a fill runs this far under its neighbours
CELL = 20.0
# real verges and islands that look like a leftover (seen on the map one by one): a point in each
KEEP = [(286, -65), (-438, -332), (-394, -518), (-192, -499), (548, 70), (573, 64)]
STYLE = ("pattern", "unit", "angle", "colour")


class Scraps:
    def __init__(self, ground, streets, landscape, buildings, trees):
        kind = lambda c: gm.KIND.get(c, gm.BASE)
        g = [(gm.poly(f["rings"]), f["cls"], f) for f in ground["features"]]
        s = [(gm.poly(f["rings"]), f["type"], f) for f in landscape["surfaces"]]
        self.soft = unary_union([p for p, c, _ in s if kind(c) == gm.BASE])
        self.road = unary_union([p for p, c, _ in g if kind(c) in (gm.ROAD, gm.PARKING)])
        hard = unary_union([p for p, c, _ in g if kind(c) != gm.BASE]).difference(self.soft)
        hard = shapely.set_precision(unary_union([hard] + [p for p, c, _ in s if kind(c) != gm.BASE]), 0.01)
        self.walks = [(p, c, f) for p, c, f in g + s if kind(c) == gm.WALK and c not in ("tactile", "crosswalk", "steps")]
        self.walk_tree = shapely.STRtree([p for p, *_ in self.walks])
        self.pads = unary_union([p for p, c, _ in g if c == "tactile"])
        walk = unary_union([p for p, *_ in self.walks])
        flights = [Polygon(q["bottom"] + q["top"][::-1]).buffer(0.15) for k in ("steps", "ramps") for q in landscape[k]]
        # a scrap can run under a wall's edge: buildings are cut out with nothing to spare
        house = [gm.poly([p["outer"], *p.get("holes", [])]) for b in buildings["buildings"] for p in b.get("parts", [])]
        self.keep_out = unary_union(flights + [h.buffer(0.02) for h in house])
        self.lawns = unary_union([LineString(q["path"]).buffer(q["lawn"] + 0.4) for q in streets["sidewalks"] if q["lawn"] > 0.05])
        self.curbs = unary_union([LineString([p[:2] for p in c["path"]]) for c in streets["curbs"]])
        self.trunks = unary_union([Point(t["x"], t["y"]).buffer(TRUNK, quad_segs=3) for t in trees])
        x1, y1 = rasters.X0 + rasters.NX - 1, rasters.Y0 + rasters.NY - 1
        self.open = box(rasters.X0, rasters.Y0, x1, y1).difference(hard).difference(self.soft)
        self.paved, self.green = self.cells(unary_union([walk, self.road]), x1, y1), self.cells(self.soft, x1, y1)

    @staticmethod
    def cells(area, x1, y1):
        """`area` with a small margin, cut into CELL m squares."""
        area, out = area.buffer(0.04), {}
        for i in range(math.floor(rasters.X0 / CELL), math.ceil(x1 / CELL)):
            for j in range(math.floor(rasters.Y0 / CELL), math.ceil(y1 / CELL)):
                out[i, j] = shapely.clip_by_rect(area, i * CELL - 1, j * CELL - 1, (i + 1) * CELL + 1, (j + 1) * CELL + 1)
        return out

    @staticmethod
    def share(g, cells):
        """Share of g's outline that lies on the area of `cells`."""
        x0, y0, x1, y1 = g.bounds
        n = 0.0
        for i in range(int(x0 // CELL), int(x1 // CELL) + 1):
            for j in range(int(y0 // CELL), int(y1 // CELL) + 1):
                if (i, j) in cells:
                    n += shapely.clip_by_rect(g.boundary, i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL).intersection(cells[i, j]).length
        return n / g.length

    def between(self, g):
        """Paving or road on its sides, not planting."""
        return self.share(g, self.paved) > SHARE and self.share(g, self.green) < GREEN

    def by_walk(self, g):
        return len(self.walk_tree.query(g, "dwithin", 0.04)) > 0

    def find(self):
        """[(polygon, "thin" | "kerb" | "corner")]"""
        r, mitre = THIN / 2, {"join_style": 2, "mitre_limit": 2}
        opened = self.open.buffer(-r, **mitre).buffer(r + 0.02, **mitre)
        out = []
        for g in shapely.get_parts(self.open.difference(opened).difference(self.keep_out)):
            if 2 * g.area / g.length > VERGE[0] and g.length / 2 > VERGE[1]:
                continue
            if g.area > 0.03 and self.by_walk(g) and self.between(g) and not self.lawns.contains(g.representative_point()):
                out.append((g, "thin"))
        rest = self.open.difference(unary_union([g for g, _ in out]).buffer(0.03)).difference(self.keep_out)
        keep = shapely.MultiPoint(KEEP)
        for g in shapely.get_parts(rest):
            if not 0.15 < g.area < KERB_AREA or g.distance(keep) < 1.0 or not self.by_walk(g) or not self.between(g):
                continue
            width = 2 * g.area / g.length
            if width > 0.06 and g.distance(self.curbs) < 0.6:
                out.append((g, "kerb"))
            elif width > 0.06 and g.area < CORNER_AREA and width < CORNER_WIDTH:
                out.append((g, "corner"))
        return out

    def fills(self, found):
        """The found scraps as landscape surfaces, each like the walk that has most of its outline."""
        groups = {}
        for g, _ in found:
            best, most = None, 0.0
            edge = g.boundary
            for k in self.walk_tree.query(g, "dwithin", 0.04):
                n = edge.intersection(self.walks[k][0].buffer(0.05)).length
                if n >= most:     # the later one is painted on top
                    best, most = self.walks[k], n
            style = {q: best[2][q] for q in STYLE if best[2].get(q) is not None}
            groups.setdefault(json.dumps([best[1], style], sort_keys=True), []).append(g.buffer(LAP, join_style=2, mitre_limit=2))
        cut = unary_union([self.soft, self.road, self.pads, self.keep_out, self.trunks])
        out = []
        for key, gs in groups.items():
            cls, style = json.loads(key)
            for g in shapely.get_parts(unary_union(gs).difference(cut)):
                if g.geom_type != "Polygon" or g.area < 0.04:
                    continue
                g = g.simplify(0.01)
                rings = [[[round(x, 2), round(y, 2)] for x, y in q.coords[:-1]] for q in (g.exterior, *g.interiors)]
                out.append({"id": f"walk_scraps:{len(out)}", "type": cls, "rings": rings, **style, "area": "walk_scraps"})
        return out


def summary(found):
    return ", ".join(f"{sum(k == w for _, w in found)} {k} ({sum(g.area for g, w in found if w == k):.0f} m2)"
                     for k in ("thin", "kerb", "corner"))


def pave(landscape, trees, out_dir):
    """Surfaces for the scraps of the merged landscape (build_landscape.py), and what was found."""
    rest = gm.load("ground.json", out_dir), gm.load("streets.json", out_dir)
    fills, found = [], []
    for _ in range(2):      # the second round takes what the first one has closed in
        s = Scraps(*rest, {**landscape, "surfaces": fills + landscape["surfaces"]}, gm.load("buildings.json"), trees)
        new = s.find()
        fills, found = fills + s.fills(new), found + new
    for k, q in enumerate(fills):
        q["id"] = f"walk_scraps:{k}"
    return fills, found


if __name__ == "__main__":
    left = Scraps(*(gm.load(f, OUT) for f in ("ground.json", "streets.json", "landscape.json", "buildings.json")),
                  gm.load("trees.json", OUT)["trees"]).find()
    print(f"{len(left)} scraps: {summary(left)}; at least 0.1 m2: {sum(g.area >= 0.1 for g, _ in left)}")
    for g, k in sorted(left, key=lambda t: -t[0].area)[:25]:
        p = g.representative_point()
        print(f"  {k:6} ({p.x:7.1f}, {p.y:7.1f})  {g.area:5.1f} m2  {2 * g.area / g.length:4.2f} m wide")
