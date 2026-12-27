"""data/bus_routes.json (the study) + the stops of data/raw/<AOI>/bus_routes.json (fetch_bus_routes.py) -> public/data/bus_routes.json.

Stops get their OSM position and name; nothing here knows lanes: src/npc/cars/buses.ts finds them by street and place, so
the file outlives a rebuild of npc_nav.json (its `corners` do not: run scripts/bus-corners.mjs after one). Without the raw file the positions of the last build are kept.
"""
import json

from config import OUT, ROOT, to_local
from fetch_bus_routes import BUS_RAW

SRC = ROOT / "data" / "bus_routes.json"
DST = OUT / "bus_routes.json"


def positions(refs):
    if not BUS_RAW.exists():
        have = {s["id"]: s for s in json.loads(DST.read_text("utf8"))["stops"]}
        return {r: have[r] for r in refs}
    best = {}
    for e in json.loads(BUS_RAW.read_text("utf8"))["elements"]:
        t = e.get("tags", {})
        r = t.get("ref")
        if e["type"] != "node" or r not in refs or (r in best and best[r]["timestamp"] > e["timestamp"]):
            continue
        best[r] = e
    out = {}
    for r, e in best.items():
        x, y = to_local(e["lon"], e["lat"])
        out[r] = {"id": r, "name": e["tags"].get("name", "").replace("Forbest", "Forbes"), "at": [round(x, 1), round(y, 1)]}
    return out


def minutes(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def main():
    d = json.loads(SRC.read_text("utf8"))
    refs = {s for p in d["paths"].values() for s in p["stops"]}
    pos = positions(refs)
    for r, at in d.get("at", {}).items():
        if r in pos:
            pos[r] = {**pos[r], "at": at}
    if refs - pos.keys():
        raise SystemExit(f"no OSM stop for {sorted(refs - pos.keys())}")
    # the lines round the corners are found by scripts/bus-corners.mjs on the built network: kept
    was = json.loads(DST.read_text("utf8")) if DST.exists() else {}
    corners, bays = was.get("corners", []), was.get("bays", {})
    out = {
        "shape": d["shape"],
        "stops": [pos[r] for r in sorted(refs, key=int)],
        "paths": {k: {"from": d["edges"][p["from"]], "to": d["edges"][p["to"]], "streets": p["streets"], "stops": p["stops"], **({"turn": p["turn"]} if "turn" in p else {})}
                  for k, p in d["paths"].items()},
        "routes": [{"no": r["no"], "name": r["name"], "every": [r["weekday"], r["saturday"], r["sunday"]], "span": [minutes(t) for t in r["span"]],
                    "phase": r["phase"], **({"flat": True} if r.get("flat") else {}), "go": r["go"]} for r in d["routes"]],
        "corners": corners,
        "bays": bays,
    }
    DST.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), "utf8")
    print(f"{DST}: {len(out['routes'])} routes, {len(out['stops'])} stops, {DST.stat().st_size / 1e3:.1f} kB")


if __name__ == "__main__":
    main()
