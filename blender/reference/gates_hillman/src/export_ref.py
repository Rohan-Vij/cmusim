"""Merged reference for the Gates + Hillman complex (the stock exporter only takes one OSM id).

    cd pipeline && uv run python ../blender/reference/gates_hillman/src/export_ref.py [--pad 25]

Footprint = Gates relation/21724637 + Hillman way/1569847706 + covered connector way/1569847708
(all members of relation/21724638 "Gates and Hillman Centers"). Neighbours that are part of the complex are dropped.
"""
import json
import sys
from pathlib import Path

PIPE = Path(__file__).resolve().parents[4] / "pipeline"
sys.path.insert(0, str(PIPE))
import export_reference as er  # noqa: E402
from config import ROOT  # noqa: E402

GATES, HILLMAN, CONNECTOR = 21724637, 1569847706, 1569847708
Base = er.OsmData


class Merged(Base):
    def relation_polygon(self, rel, *a, **k):
        g = Base.relation_polygon(self, rel, *a, **k)
        if rel is self.rels.get(GATES):
            g = g.union(self.way_polygon(self.ways[HILLMAN])).union(self.way_polygon(self.ways[CONNECTOR]))
        return g


er.OsmData = Merged
pad = float(sys.argv[sys.argv.index("--pad") + 1]) if "--pad" in sys.argv else 25.0
er.main(f"relation/{GATES}", "gates_hillman", pad)
p = ROOT / "blender" / "reference" / "gates_hillman" / "ref.json"
ref = json.loads(p.read_text())
drop = (f"way/{HILLMAN}", "relation/21724638", "relation/21724636", f"way/{CONNECTOR}", "way/1569847709")
ref["neighbors"] = [n for n in ref["neighbors"] if not n["id"].split("#")[0] in drop]
ref["name"] = "Gates and Hillman Centers"
ref["notes"] += " Merged footprint: Gates relation/21724637 + Hillman way/1569847706 + connector way/1569847708."
p.write_text(json.dumps(ref, separators=(",", ":")))
print("footprint rings:", len(ref["footprint"]), "neighbors kept:", [n["id"] for n in ref["neighbors"]])
