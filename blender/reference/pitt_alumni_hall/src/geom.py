"""Geometry helpers for facades.py (exec'd in its namespace; needs W(u, v), math, np, bpy, bmesh).
Copied from the Pittsburgh Athletic Association hero (same author conventions): wall frames, convex-solid mesh
builder with box UVs, extrusions, arches, beams and the wall skin with rectangular holes."""
# ------------------------------------------------------------------ geometry builder
class Fr:
    """wall frame in plan G: origin o, unit direction d along the wall, outward normal n (both explicit)"""

    def __init__(s, o, d, n):
        s.o, s.d, s.n = o, d, n

    def uv(s, ss, w):
        return (s.o[0] + ss * s.d[0] + w * s.n[0], s.o[1] + ss * s.d[1] + w * s.n[1])

    def P(s, ss, w, z):
        return (*W(*s.uv(ss, w)), z)


class MB:
    """one output object; faces of convex solids, each face oriented away from its solid's centroid"""

    def __init__(s):
        s.v, s.f, s.m, s.mats = [], [], [], []

    def _mi(s, m):
        if m not in s.mats:
            s.mats.append(m)
        return s.mats.index(m)

    def solid(s, pts, faces, m):
        P = [np.array(p, float) for p in pts]
        cen = sum(P) / len(P)
        mi = s._mi(m)
        for f in faces:
            fp = [P[i] for i in f]
            nrm = np.zeros(3)
            for i in range(1, len(fp) - 1):
                nrm += np.cross(fp[i] - fp[0], fp[i + 1] - fp[0])
            if np.linalg.norm(nrm) < 1e-10:
                continue
            fc = sum(fp) / len(fp)
            if nrm @ (fc - cen) < 0:
                f = f[::-1]
            base = len(s.v)
            s.v += [tuple(P[i]) for i in f]
            s.f.append(tuple(range(base, base + len(f))))
            s.m.append(mi)

    def mesh(s, name, coll, props=None):
        if not s.f:
            return None
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        for mt in s.mats:
            me.materials.append(bpy.data.materials[mt])
        for p, mi in zip(me.polygons, s.m):
            p.material_index = mi
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
        bm.to_mesh(me)
        bm.free()
        me.update()
        box_uv(me)
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        for k, v in (props or {}).items():
            ob[k] = v
        return ob


def box_uv(me):
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.y, co.z) if ax == 0 else (co.x, co.z) if ax == 1 else (co.x, co.y)


def prism_faces(n):
    return [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]


def ext(mb, fr, poly_sz, w0, w1, m):
    """convex polygon in (s, z) extruded from w0 to w1"""
    if len(poly_sz) < 3 or w1 - w0 < 1e-5:
        return
    pts = [fr.P(a, w0, z) for a, z in poly_sz] + [fr.P(a, w1, z) for a, z in poly_sz]
    mb.solid(pts, prism_faces(len(poly_sz)), m)


def ext_sw(mb, fr, poly_sw, z0, z1, m):
    """convex polygon in plan (s, w) extruded from z0 to z1"""
    pts = [fr.P(a, w, z0) for a, w in poly_sw] + [fr.P(a, w, z1) for a, w in poly_sw]
    mb.solid(pts, prism_faces(len(poly_sw)), m)


def box(mb, fr, s0, s1, w0, w1, z0, z1, m):
    if s1 - s0 > 1e-4 and w1 - w0 > 1e-4 and z1 - z0 > 1e-4:
        ext(mb, fr, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], w0, w1, m)


def semi(sc, r, zs, n):
    return [(sc - r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(n + 1)]


def arch_poly(sc, r, z0, zs, n):
    return [(sc - r, z0), (sc + r, z0)] + list(reversed(semi(sc, r, zs, n)))


def ring(mb, fr, sc, r0, r1, zs, w0, w1, m, n=10, a0=0.0, a1=math.pi):
    for k in range(n):
        t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        ext(mb, fr, [(sc + r0 * math.cos(t0), zs + r0 * math.sin(t0)), (sc + r1 * math.cos(t0), zs + r1 * math.sin(t0)),
                     (sc + r1 * math.cos(t1), zs + r1 * math.sin(t1)), (sc + r0 * math.cos(t1), zs + r0 * math.sin(t1))],
            w0, w1, m)


def disc(mb, fr, sc, zc, r, w0, w1, m, n=10):
    ext(mb, fr, [(sc + r * math.cos(2 * math.pi * k / n), zc + r * math.sin(2 * math.pi * k / n)) for k in range(n)],
        w0, w1, m)


def beam(mb, p0, p1, wd, ht, m, up=(0.0, 0.0, 1.0)):
    a, b = np.array(p0, float), np.array(p1, float)
    t = (b - a) / np.linalg.norm(b - a)
    side = np.cross(t, np.array(up))
    if np.linalg.norm(side) < 1e-6:
        side = np.cross(t, np.array((1.0, 0.0, 0.0)))
    side /= np.linalg.norm(side)
    upv = np.cross(side, t)
    pts = []
    for e in (a, b):
        for ss, uu in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append(tuple(e + side * ss * wd / 2 + upv * uu * ht / 2))
    mb.solid(pts, [[0, 1, 2, 3], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], m)


def P3(u, v, z):
    return (*W(u, v), z)


# ------------------------------------------------------------------ convex clipping + skin with holes
def area2(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly)))


def ccw(poly):
    return poly if area2(poly) > 0 else list(reversed(poly))


def clip(poly, outline):
    out = list(poly)
    n = len(outline)
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        inp, out = out, []
        if not inp:
            break

        def inside(p):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= -1e-9

        def inter(p, q):
            x1, y1 = p
            x2, y2 = q
            x3, y3 = a
            x4, y4 = b
            den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
            return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))

        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            if inside(q):
                if not inside(p):
                    out.append(inter(p, q))
                out.append(q)
            elif inside(p):
                out.append(inter(p, q))
    ded = []
    for p in out:
        if not ded or abs(p[0] - ded[-1][0]) + abs(p[1] - ded[-1][1]) > 1e-6:
            ded.append(p)
    if len(ded) > 1 and abs(ded[0][0] - ded[-1][0]) + abs(ded[0][1] - ded[-1][1]) < 1e-6:
        ded.pop()
    return ded


def H(s0, s1, z0, z1, kind=None, w_in=0.0):
    return (s0, s1, z0, z1, kind, w_in)


def skin(fr, outline, holes, wt, m, mb):
    """wall skin w 0..wt over the convex outline [(s, z)], minus the holes (round heads get spandrel infill)"""
    outline = ccw(outline)
    smin, smax = min(p[0] for p in outline), max(p[0] for p in outline)
    zmin, zmax = min(p[1] for p in outline), max(p[1] for p in outline)
    rects = []
    for s0, s1, z0, z1, kind, w_in in holes:
        a, b, c, d = max(s0, smin), min(s1, smax), max(z0, zmin), min(z1, zmax)
        if b > a and d > c:
            rects.append((a, b, c, d))
    ss = sorted({smin, smax} | {v for r in rects for v in (r[0], r[1]) if smin < v < smax})
    zz = sorted({zmin, zmax} | {v for r in rects for v in (r[2], r[3]) if zmin < v < zmax})
    for j in range(len(zz) - 1):
        z0, z1 = zz[j], zz[j + 1]
        zm = (z0 + z1) / 2
        run, cells = None, []
        for k in range(len(ss) - 1):
            sm = (ss[k] + ss[k + 1]) / 2
            if not any(r[0] < sm < r[1] and r[2] < zm < r[3] for r in rects):
                run = (run[0], k + 1) if run is not None else (k, k + 1)
            elif run is not None:
                cells.append(run)
                run = None
        if run is not None:
            cells.append(run)
        for k0, k1 in cells:
            poly = clip([(ss[k0], z0), (ss[k1], z0), (ss[k1], z1), (ss[k0], z1)], outline)
            if len(poly) >= 3 and abs(area2(poly)) > 1e-5:
                ext(mb, fr, poly, 0.0, wt, m)
    for s0, s1, z0, z1, kind, w_in in holes:
        if not kind:
            continue
        r = kind[1]
        sc, zs, n = (s0 + s1) / 2, z1 - r, 12
        pts = semi(sc, r, zs, n)
        for k in range(n):
            (sa, za), (sb, zb_) = pts[k], pts[k + 1]
            poly = clip([(sa, za), (sb, zb_), (sb, z1), (sa, z1)], outline)
            if len(poly) >= 3 and abs(area2(poly)) > 1e-6:
                ext(mb, fr, poly, w_in, wt, m)

