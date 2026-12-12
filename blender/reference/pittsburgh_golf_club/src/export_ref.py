"""Merged reference for the Pittsburgh Golf Club clubhouse complex (the stock exporter only takes one OSM id).

    cd pipeline && uv run python ../blender/reference/pittsburgh_golf_club/src/export_ref.py [--pad 25]

Footprint = way/544173624 (west building: racquet hall + wing, building=commercial) + way/544173665 (the clubhouse, building=yes), both
tagged name="Pittsburgh Golf Club". The clubhouse way is dropped from the neighbours.
"""
import json
import sys
from pathlib import Path

PIPE = Path(__file__).resolve().parents[4] / "pipeline"
sys.path.insert(0, str(PIPE))
import export_reference as er  # noqa: E402
from config import ROOT  # noqa: E402

MAIN, EAST = 544173624, 544173665
Base = er.OsmData


class Merged(Base):
    def way_polygon(self, way, *a, **k):
        g = Base.way_polygon(self, way, *a, **k)
        if way is self.ways.get(MAIN):
            g = g.union(Base.way_polygon(self, self.ways[EAST]))
        return g


er.OsmData = Merged
pad = float(sys.argv[sys.argv.index("--pad") + 1]) if "--pad" in sys.argv else 25.0
er.main(f"way/{MAIN}", "pittsburgh_golf_club", pad)
p = ROOT / "blender" / "reference" / "pittsburgh_golf_club" / "ref.json"
ref = json.loads(p.read_text())
ref["neighbors"] = [n for n in ref["neighbors"] if n["id"].split("#")[0] != f"way/{EAST}"]
ref["notes"] += f" Merged footprint: way/{MAIN} (west building) + way/{EAST} (clubhouse)."
p.write_text(json.dumps(ref, separators=(",", ":")))
print("footprint rings:", len(ref["footprint"]), "area", ref.get("footprintArea"), "neighbors kept:", [n["id"] for n in ref["neighbors"]])
