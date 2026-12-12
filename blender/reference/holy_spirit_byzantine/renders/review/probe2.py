"""Plane probe (read-only): glass / lead / wall planes at the S nave window u 195.34, the N transept front east corner,
the tray cornice crosses, the chimney cap and the rectory rim band."""
import bpy, math
TH = math.radians(35.2); C, S = math.cos(TH), math.sin(TH)
def G(x, y): return (x * C + y * S, -x * S + y * C)
def dump(tag, oname, region, mats=None):
    o = bpy.data.objects[oname]; M = o.matrix_world; R = M.to_3x3().normalized(); me = o.data
    seen = set()
    for p in me.polygons:
        mn = me.materials[p.material_index].name if me.materials and me.materials[p.material_index] else "NONE"
        if mats and mn not in mats: continue
        c = M @ p.center; n = R @ p.normal; u, v = G(c.x, c.y); nu, nv = G(n.x, n.y)
        if not region(u, v, c.z): continue
        vs = [M @ me.vertices[i].co for i in p.vertices]
        gu = [G(q.x, q.y) for q in vs]
        k = (mn, round(nu, 2), round(nv, 2), round(n.z, 2), round(min(a for a, _ in gu), 3), round(max(a for a, _ in gu), 3), round(min(b for _, b in gu), 3), round(max(b for _, b in gu), 3), round(min(q.z for q in vs), 2), round(max(q.z for q in vs), 2))
        if k in seen: continue
        seen.add(k); print(tag, oname, *k)
win = lambda u, v, z: 194.3 < u < 196.4 and 192.4 < v < 192.9 and 7.9 < z < 8.7
dump("WIN", "M_Nave", win)
dump("WIN", "HOLY_SPIRIT_BYZANTINE_WINDOW_DETAIL", win)
ncorner = lambda u, v, z: 221.9 < u < 223.0 and 212.5 < v < 212.9 and 12.5 < z < 14.5
dump("NCOR", "HOLY_SPIRIT_BYZANTINE_FACADE_N", ncorner)
scorner = lambda u, v, z: 221.9 < u < 223.0 and 186.4 < v < 186.8 and 9.5 < z < 11
dump("SCOR", "HOLY_SPIRIT_BYZANTINE_FACADE_S", scorner)
tray = lambda u, v, z: 216.5 < u < 217.5 and 184.4 < v < 184.8 and 8.9 < z < 9.4
dump("TRAY", "HOLY_SPIRIT_BYZANTINE_FACADE_S", tray)
dump("TRAY", "HOLY_SPIRIT_BYZANTINE_TRIM_DETAIL", tray)
rim = lambda u, v, z: 233 < u < 235 and 178.5 < v < 181.5 and 10.0 < z < 12
dump("RIM", "M_Rectory", rim)
dump("RIM", "M_RectoryRim_S", rim)
