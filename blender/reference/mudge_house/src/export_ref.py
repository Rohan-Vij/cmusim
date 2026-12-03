"""Merged reference for the Mudge House complex (the stock exporter only takes one OSM id).

    cd pipeline && uv run python ../blender/reference/mudge_house/src/export_ref.py [--pad 25]

Footprint = Mudge House A way/27591703 (east, Morewood Ave side) + B way/27591706 (north)
+ C way/27591702 (south). The three wings form one U-shaped complex, so the verify footprint and
the lidar points must cover all three. B and C are dropped from `neighbors`.
"""
import json
import sys
from pathlib import Path

PIPE = Path(__file__).resolve().parents[4] / "pipeline"
sys.path.insert(0, str(PIPE))
import export_reference as er  # noqa: E402
from config import ROOT  # noqa: E402

A, B, C = 27591703, 27591706, 27591702
Base = er.OsmData


class Merged(Base):
    def way_polygon(self, way, *a, **k):
        g = Base.way_polygon(self, way, *a, **k)
        if way is self.ways.get(A):
            g = g.union(Base.way_polygon(self, self.ways[B])).union(Base.way_polygon(self, self.ways[C]))
        return g


er.OsmData = Merged
pad = float(sys.argv[sys.argv.index("--pad") + 1]) if "--pad" in sys.argv else 25.0
er.main(f"way/{A}", "mudge_house", pad)
p = ROOT / "blender" / "reference" / "mudge_house" / "ref.json"
ref = json.loads(p.read_text())
drop = (f"way/{B}", f"way/{C}")
ref["neighbors"] = [n for n in ref["neighbors"] if n["id"].split("#")[0] not in drop]
ref["name"] = "Mudge House"
ref["notes"] += f" Merged footprint: Mudge House A way/{A} + B way/{B} + C way/{C}."
p.write_text(json.dumps(ref, separators=(",", ":")))
print("footprint rings:", len(ref["footprint"]), "area", ref["footprintArea"],
      "neighbors kept:", [n["id"] for n in ref["neighbors"]])
