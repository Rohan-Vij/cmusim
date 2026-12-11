"""Read-only: material slots and per-slot face counts of the massing objects (never saves)."""
import bpy, collections, math
TH = math.radians(30.5); C, S = math.cos(TH), math.sin(TH); OX, OY = 597.25, -79.822
for o in bpy.data.collections["BEELER_5111_MASSING"].objects:
    me = o.data
    cnt = collections.Counter(p.material_index for p in me.polygons)
    print("SLOTS", o.name, [m.name if m else None for m in me.materials], dict(cnt), "hide_render", o.hide_render)
    for p in me.polygons:
        m = me.materials[p.material_index] if p.material_index < len(me.materials) else None
        if m is None:
            c = o.matrix_world @ p.center; x, y = c.x - OX, c.y - OY
            print("  NONEFACE", o.name, "u", round(x * C + y * S, 2), "v", round(-x * S + y * C, 2), "z", round(c.z, 2), "n", tuple(round(a, 2) for a in p.normal), "area", round(p.area, 2))
