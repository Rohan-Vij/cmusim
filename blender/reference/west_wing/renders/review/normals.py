"""Read-only normal check for the west_wing skins (never saves)."""
import bpy, math, collections
TH = math.radians(-16.1); C, S = math.cos(TH), math.sin(TH)
def g(vx, vy): return (vx * C + vy * S, -vx * S + vy * C)   # world dir -> grid dir
for c in bpy.data.collections["WEST_WING"].children:
    for o in c.objects:
        R = o.matrix_world.to_3x3()
        acc = collections.Counter()
        for p in o.data.polygons:
            if p.area < 0.5: continue
            n = (R @ p.normal).normalized()
            if abs(n.z) > 0.5: acc["up" if n.z > 0 else "down"] += p.area; continue
            du, dv = g(n.x, n.y)
            k = ("+u" if du > 0 else "-u") if abs(du) > abs(dv) else ("+v" if dv > 0 else "-v")
            acc[k] += p.area
        print("NRM", o.name, {k: round(v, 1) for k, v in acc.most_common()})
