"""Checks on the NPC network (run by build_npc_nav.py; `fail` lines are errors, the rest is information)."""
import math
from collections import defaultdict

import numpy as np
import shapely
import shapely.ops
from shapely.geometry import LineString, Point

from npc_lanes import CLIP, min_radius, resample


def report(nav, W, net, parked):
    fails = 0
    def bad(name, items, show=10):
        nonlocal fails
        fails += len(items)
        print(f"  {'fail' if items else 'ok  '} {name}: {len(items)}" + (f" {items[:show]}" if items else ""))
    lanes, turns, js, nodes, edges, spots = (nav[k] for k in ("lanes", "turns", "junctions", "nodes", "edges", "spots"))
    at = lambda p: (round(p[0]), round(p[1]))
    # lanes
    out, inn = defaultdict(list), defaultdict(list)
    for t in turns:
        out[t["from"]].append(t)
        inn[t["to"]].append(t)
    print("audit: lanes")
    bad("lanes with no way on", [(l["id"], l["road"], at(l["path"][-1])) for l in lanes if not out[l["id"]] and not l["edgeOut"]])
    bad("lanes nothing leads into", [(l["id"], l["road"], at(l["path"][0])) for l in lanes if not inn[l["id"]] and not l["edgeIn"]])
    bad("turns that miss their lanes", [t["id"] for t in turns if math.dist(t["path"][0], lanes[t["from"]]["path"][-1]) > 0.05 or math.dist(t["path"][-1], lanes[t["to"]]["path"][0]) > 0.05])
    r = [(l["id"], l["road"], round(min_radius(l["path"]), 1)) for l in lanes]
    bad("lanes tighter than 6 m", [x for x in r if x[2] < 6])
    r = [(t["id"], t["kind"], round(min_radius(t["path"]), 1), at(t["path"][0])) for t in turns]
    bad("turns tighter than 4 m", [x for x in r if x[2] < 4])
    solid = []
    for l in lanes + turns:
        P, _ = resample(l["path"], 0.5)
        P = np.concatenate([P, P])
        if W.look(W.solid, P[:, 0], P[:, 1]).any():
            q = P[W.look(W.solid, P[:, 0], P[:, 1])][0]
            solid.append((l.get("road", "turn"), l["id"], at(q)))
    bad("driving through something solid", solid)
    L = [LineString(l["path"]) for l in lanes]
    tree = shapely.STRtree(L)
    close = []
    for i, g in enumerate(L):
        for j in tree.query(g.buffer(2.2)):
            if j <= i:
                continue
            d = g.distance(L[j])
            if d < 2.2 and not (net_deck(lanes[i]) != net_deck(lanes[int(j)])):
                p = shapely.ops.nearest_points(g, L[j])[0]
                close.append((i, int(j), round(d, 1), at((p.x, p.y))))
    bad("lanes closer than 2.2 m", close)
    boxes = shapely.STRtree(parked) if parked else None
    hit = [(l.get("road", "turn"), l["id"], at(l["path"][0])) for l in lanes + turns if len(boxes.query(LineString(l["path"]).buffer(0.95), predicate="intersects"))]
    bad("over a parked car", hit)
    reach = {l["id"] for l in lanes if l["edgeIn"]}
    st = list(reach)
    while st:
        for t in out[st.pop()]:
            if t["to"] not in reach:
                reach.add(t["to"])
                st.append(t["to"])
    bad("lanes no car can reach", [l["id"] for l in lanes if l["id"] not in reach])
    bad("signal lanes without a green", [(j["id"], k) for j in js if j["control"] == "signal" for k in range(1) if {l["id"] for l in lanes if l["junction"] == j["id"]} - {i for p in j["phases"] for i in p}])
    # walks
    print("audit: walks")
    parent = list(range(len(nodes)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for e in edges:
        parent[find(e["a"])] = find(e["b"])
    size = defaultdict(float)
    for e in edges:
        size[find(e["a"])] += LineString(e["path"]).length
    top = max(size, key=size.get)
    print(f"  {sum(size.values()) / 1000:.1f} km of paths, {size[top] / sum(size.values()):.1%} in the main network, others "
          f"{[(round(v), at(nodes[k])) for k, v in sorted(size.items(), key=lambda q: -q[1]) if k != top][:12]}")
    blocked, road, narrow, lost = [], [], [], []
    for k, e in enumerate(edges):
        if e.get("z"):
            continue
        P, _ = resample(e["path"], 0.25)
        if W.look(W.solid, P[:, 0], P[:, 1]).any():
            blocked.append((k, e["kind"], at(P[W.look(W.solid, P[:, 0], P[:, 1])][0])))
        if e["kind"] != "crosswalk":
            m = W.look(W.major, P[:, 0], P[:, 1])
            if m.sum() > 2:
                road.append((k, e["kind"], at(P[m][0])))
            if W.look(W.full, P[:, 0], P[:, 1]).min() < 0.25:
                narrow.append((k, at(P[int(np.argmin(W.look(W.full, P[:, 0], P[:, 1])))])))
    bad("paths through something solid", blocked)
    bad("paths on the carriageway away from crosswalks", road)
    bad("paths closer than 0.25 m to an obstacle", narrow)
    bad("path ends that miss their nodes", [k for k, e in enumerate(edges) if math.dist(e["path"][0], nodes[e["a"]]) > 0.05 or math.dist(e["path"][-1], nodes[e["b"]]) > 0.05])
    used = {n for e in edges for n in (e["a"], e["b"])}
    bad("orphan nodes", [n for n in range(len(nodes)) if n not in used])
    print("audit: spots")
    bad("spots off the network", [k for k, s in enumerate(spots) if not 0 <= s["node"] < len(nodes)])
    kinds = defaultdict(int)
    main = defaultdict(int)
    for s in spots:
        kinds[s["kind"]] += 1
        main[s["kind"]] += find(s["node"]) == find(top)
    print(f"  {dict(kinds)}; on the main network {dict(main)}")
    bad("doors and stands inside something solid", [(s["kind"], at(s["at"])) for s in spots if s["kind"] in ("door", "stand", "lawn", "busstop") and W.look(W.solid, *s["at"])])
    bad("spots over 27 m from their node", [(s["kind"], at(s["at"]), round(math.dist(s["at"], nodes[s["node"]]))) for s in spots if math.dist(s["at"], nodes[s["node"]]) > 27])
    print(f"audit: {fails} failures")
    return fails


def net_deck(l):
    return False
