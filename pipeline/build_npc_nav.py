"""NPC navigation: driving lanes, junctions, the walking graph and activity spots -> public/data/npc_nav.json.

  uv run python build_npc_nav.py                          # build, audit
  uv run python build_npc_nav.py --plan out.png x y half [px/m]   # also draw a plan of a place (repeatable)

Inputs: OSM (data/raw), the built public/data files and the heroes' collision meshes (scripts/npc-hero-mesh.mjs reads the
packed glbs). Contract: src/npc/types.ts; overview: docs/NPC.md. Parts: npc_lanes.py, npc_walks.py, npc_spots.py,
npc_plan.py.
"""
import json
import math
import os
import pickle
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

import npc_audit
import npc_lanes
import npc_plan
import npc_spots
import npc_walks
from config import OUT, ROOT
from osm import OsmData


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def hero_meshes():
    """(triangles of the collision proxies, [(slug, osm, kind, triangles)] of doors and glass)"""
    with tempfile.TemporaryDirectory() as tmp:
        b, j = Path(tmp) / "hero.bin", Path(tmp) / "hero.json"
        subprocess.run(["node", "scripts/npc-hero-mesh.mjs", str(b), str(j)], cwd=ROOT, check=True)
        a = np.fromfile(b, np.float32).astype(float)
        rows = json.loads(j.read_text())
    get = lambda r: a[r["start"]:r["start"] + r["count"]].reshape(-1, 3, 3)
    return np.concatenate([get(r) for r in rows if r["kind"] == "collider"]), [(r["slug"], r["osm"], r["kind"], get(r)) for r in rows if r["kind"] != "collider"]


def r2(p):
    return [round(float(p[0]), 2), round(float(p[1]), 2)]


def main():
    t0 = time.time()
    osm = OsmData()
    data = {k: load(f"{k}.json") for k in ("streets", "landscape", "ground")}
    data["buildings"] = load("buildings.json")["buildings"]
    data["trees"] = load("trees.json")["trees"]
    bridges = load("bridges.json")["bridges"]
    data["parked"] = parked = npc_spots.parked_boxes(load("parked_cars.json"))
    data["buses"] = load("bus_routes.json") if (OUT / "bus_routes.json").exists() else None
    terrain = npc_walks.Terrain(load("meta.json"), OUT / "terrain.bin")
    net, lanes, turns, junctions = npc_lanes.build(osm, data["streets"], data["landscape"], bridges, parked)
    print(f"lanes: {len(lanes)}, turns {len(turns)}, junctions {len(junctions)} ({time.time() - t0:.0f} s)")
    cache = os.environ.get("NPC_NAV_CACHE")      # while working on the later steps: keep the slow masks and centre lines
    if cache and Path(cache).exists():
        W, parts = pickle.loads(Path(cache).read_bytes())
        W.net, W.log = net, print
    else:
        collider, parts = hero_meshes()
        W = npc_walks.Walks(data, net, terrain, collider)
        print(f"masks ({time.time() - t0:.0f} s)")
        W.skeleton()
        if cache:
            W.net = W.log = None
            Path(cache).write_bytes(pickle.dumps((W, parts)))
            W.net, W.log = net, print
    print(f"skeleton: {len(W.g.edges)} edges ({time.time() - t0:.0f} s)")
    W.crosswalks(net.crosswalks)
    W.decks(bridges)
    jp = np.array([j["at"] for j in junctions if len(j["arms"]) > 2])
    W.bridge_gaps(jp)
    W.classify()
    spots = npc_spots.build(W, osm, data, parts, lanes, terrain, net)
    W.g.compact()
    W.clear({s["node"] for s in spots})
    for k, e in list(W.g.edges.items()):         # straightened over a wall's corner, or a door behind a thin wall
        if e["kind"] != "crosswalk" and e.get("z") is None:
            P, _ = npc_lanes.resample(np.round(e["P"], 2), 0.25)      # as it is written
            if W.look(W.solid, P[:, 0], P[:, 1]).any():
                print(f"  dropped a path through a wall at {P[len(P) // 2].round()}")
                del W.g.edges[k]
    # over a retaining wall or down a cliff in the ground, with no steps, ramp or bridge there
    built = shapely.unary_union([Polygon([*s["bottom"], *reversed(s["top"])]).buffer(0.5) for k in ("steps", "ramps") for s in data["landscape"][k]])
    shapely.prepare(built)
    for k, e in list(W.g.edges.items()):
        if e["kind"] not in ("crosswalk", "steps") and e.get("z") is None:
            P, _ = npc_lanes.resample(e["P"], 0.5)
            fall = np.abs(np.diff(terrain.at(P[:, 0], P[:, 1])))
            q = int(fall.argmax())
            if fall[q] > 1.25 and not shapely.contains_xy(built, *P[q]):
                print(f"  dropped a path down a cliff at {P[q].round()}: {fall[q]:.1f} m in 0.5 m")
                del W.g.edges[k]
    m, ids = W.g.finish()
    spots = [{**s, "node": m[s["node"]]} for s in spots if s["node"] in m]
    print(f"walks: {len(W.g.nodes)} nodes, {len(W.g.edges)} edges, {len(spots)} spots ({time.time() - t0:.0f} s)")
    cws = [(ids[k], LineString(W.g.edges[ids[k]]["P"]), W.g.edges[ids[k]]["width"]) for k in W.cw]
    lane_cw = npc_lanes.finish(net, lanes, turns, junctions, cws)
    nav = prune(output(W, lanes, turns, junctions, spots, lane_cw))
    out = OUT / "npc_nav.json"
    out.write_text(lines(nav), encoding="utf-8", newline="\n")
    print(f"npc_nav.json {out.stat().st_size / 1024:.0f} KB ({time.time() - t0:.0f} s)")
    npc_audit.report(nav, W, net, parked)
    a = sys.argv[1:]
    for k, v in enumerate(a):
        if v == "--plan":
            q = [x for x in a[k + 2:k + 6]]
            nums = []
            for x in q:
                try:
                    nums.append(float(x))
                except ValueError:
                    break
            npc_plan.draw(a[k + 1], nav, *nums)


def lines(nav, size=24000):
    """JSON with a line break after every ~24 KB of whole items, so that the app can parse it a piece at a time
    (src/npc/nav.ts parseNav)."""
    out = []
    for key, items in nav.items():
        rows, row, n = [], [], 0
        for it in items:
            t = json.dumps(it, separators=(",", ":"))
            row.append(t)
            n += len(t)
            if n > size:
                rows.append(",".join(row))
                row, n = [], 0
        if row:
            rows.append(",".join(row))
        out.append(f'"{key}":[\n' + ",\n".join(rows) + "\n]")
    return "{\n" + ",\n".join(out) + "\n}\n"


def prune(nav):
    """Without the turns no car could make (another way exists), then without lanes nothing leads into or out of; ids stay
    the indices."""
    lanes, turns = {l["id"]: l for l in nav["lanes"]}, {t["id"]: t for t in nav["turns"]}
    count = lambda end: Counter(t[end] for t in turns.values() if not t.get("bus"))
    for t in sorted(turns.values(), key=lambda t: npc_lanes.min_radius(t["path"])):
        if npc_lanes.min_radius(t["path"]) < 2.3 and count("from")[t["from"]] > 1 and count("to")[t["to"]] > 1:
            del turns[t["id"]]
    while True:
        o, i = {t["from"] for t in turns.values()}, {t["to"] for t in turns.values()}
        gone = [k for k, l in lanes.items() if (k not in i and not l["edgeIn"]) or (k not in o and not l["edgeOut"])]
        if not gone:
            break
        for k in gone:
            print(f"  lane without a way in or out: {lanes[k]['road']} at {lanes[k]['path'][0]}")
            del lanes[k]
        turns = {k: t for k, t in turns.items() if t["from"] in lanes and t["to"] in lanes}
    L, T = {k: i for i, k in enumerate(lanes)}, {k: i for i, k in enumerate(turns)}
    keep = lambda m, ids: [m[k] for k in ids if k in m]
    for l in lanes.values():
        l["id"] = L[l["id"]]
    for t in turns.values():
        t.update(id=T[t["id"]], **{"from": L[t["from"]], "to": L[t["to"]]}, conflicts=keep(T, t["conflicts"]), yieldTo=keep(T, t["yieldTo"]))
    for j in nav["junctions"]:
        j["phases"] = [keep(L, p) for p in j["phases"]]
        for k in ("stop", "yield"):
            if k in j:
                j[k] = keep(L, j[k])
    for e in nav["edges"]:
        for k, m in (("turns", T), ("lanes", L)):
            if k in e:
                e[k] = keep(m, e[k])
                if not e[k]:
                    del e[k]
    nav["lanes"], nav["turns"] = list(lanes.values()), list(turns.values())
    return nav


def output(W, lanes, turns, junctions, spots, lane_cw):
    g = W.g
    turn_cw = {}
    for t in turns:
        for e in t["crosswalks"]:
            turn_cw.setdefault(e, []).append(t["id"])
    edges = []
    for k, e in g.edges.items():
        o = {"a": e["a"], "b": e["b"], "path": [r2(p) for p in e["P"]], "width": round(e["width"], 1), "kind": e["kind"]}
        if e.get("z") is not None:
            o["z"] = [round(z, 2) for z in e["z"]]
        if e["kind"] == "crosswalk":
            ts = turn_cw.get(k, [])
            if ts:
                o["junction"] = turns[ts[0]]["junction"]
                o["turns"] = ts
            if lane_cw.get(k):
                o["lanes"] = lane_cw[k]
        edges.append(o)
    return {
        "lanes": [{"id": l["id"], "road": l["road"], "path": npc_lanes.simplify(l["pts"]), "speed": l["speed"], "width": l["width"],
                   "junction": l.get("junction", -1), "edgeIn": bool(l["edgeIn"]), "edgeOut": bool(l["edgeOut"]),
                   "stops": sorted(round(s, 1) for s in l.get("stops", [])), **({"bus": True} if l["bus"] else {})} for l in lanes],
        "turns": [{"id": t["id"], "from": t["from"], "to": t["to"], "path": npc_lanes.simplify(t["pts"]), "kind": t["kind"], "junction": t["junction"],
                   "conflicts": sorted(t["conflicts"]), "crosswalks": t["crosswalks"], "yieldTo": sorted(t["yieldTo"]),
                   **({"bus": True} if t["bus"] else {})} for t in turns],
        "junctions": [{"id": j["id"], "at": r2(j["at"]), "control": j["control"], "phases": j["phases"], "walk": j["walk"], "green": j["green"],
                       **({"stop": sorted(j["stop"])} if j["stop"] else {}), **({"yield": sorted(j["yield"])} if j["yield"] else {})} for j in junctions],
        "nodes": [r2(p) for p in g.nodes],
        "edges": edges,
        "spots": spots,
    }


if __name__ == "__main__":
    main()
