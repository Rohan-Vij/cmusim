"""Mesh kit of the traffic vehicles (build_vehicles.py): parts are lists of faces with a colour, a part code (what
lights it or paints it), a motion code with a pivot, and either smooth or flat normals; bodies are cages smoothed by
subdivision and cut by booleans. Frame while modelling: x right, y forward, z up, origin on the road under the middle
of the wheelbase."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# part codes (src/npc/cars/material.ts)
PLAIN, PAINT, HEAD, TAIL, TURN_L, TURN_R, REVERSE, CABIN, GLASS, PAINT2, SHIRT, SKIN, HAIR, SIGN, STOP, CHROME = range(16)
# motion codes
STILL, WHEEL_F, WHEEL_R, DOOR, FORK = range(5)

GLASS_C = "#1c2329"
BLACK = "#0e0f11"
TRIM = "#1b1c1f"
DARK = "#25272b"
SEAT = "#34363b"
RUBBER = "#17181a"
RIM = "#9a9ea4"
PLATE = "#d9dad5"
LENS = "#dfe5ea"
RED = "#8e1015"
AMBER = "#c46a12"


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


class Mesh:
    """triangles with corner normals, ready to export"""

    def __init__(self):
        self.p, self.n, self.c, self.k, self.m, self.o = [], [], [], [], [], []
        self.tri = 0

    def corner(self, p, n, c, part, motion, pivot):
        self.p.append(tuple(p)); self.n.append(tuple(n)); self.c.append(c); self.k.append(part); self.m.append(motion); self.o.append(pivot)

    def face(self, pts, colour, part=PLAIN, motion=STILL, pivot=(0, 0, 0), normals=None, away=None):
        """a convex polygon, counter-clockwise from outside (or turned to face away from `away`)"""
        P = [Vector(p) for p in pts]
        n = Vector((0, 0, 0))
        for i in range(1, len(P) - 1):
            n += (P[i] - P[0]).cross(P[i + 1] - P[0])
        if n.length < 1e-12:
            return
        n.normalize()
        if away is not None and n.dot(sum(P, Vector()) / len(P) - Vector(away)) < 0:
            P.reverse(); n.negate()
            if normals:
                normals = normals[::-1]
        c = lin(colour) if isinstance(colour, str) else colour
        for i in range(1, len(P) - 1):
            for j in (0, i, i + 1):
                self.corner(P[j], normals[j] if normals else n, c, part, motion, pivot)
            self.tri += 1

    def box(self, x0, x1, y0, y1, z0, z1, colour, part=PLAIN, skip="", **kw):
        c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        V = lambda x, y, z: (x, y, z)
        F = {"l": [V(x0, y0, z0), V(x0, y1, z0), V(x0, y1, z1), V(x0, y0, z1)], "r": [V(x1, y0, z0), V(x1, y1, z0), V(x1, y1, z1), V(x1, y0, z1)],
             "b": [V(x0, y0, z0), V(x1, y0, z0), V(x1, y0, z1), V(x0, y0, z1)], "f": [V(x0, y1, z0), V(x1, y1, z0), V(x1, y1, z1), V(x0, y1, z1)],
             "u": [V(x0, y0, z0), V(x1, y0, z0), V(x1, y1, z0), V(x0, y1, z0)], "t": [V(x0, y0, z1), V(x1, y0, z1), V(x1, y1, z1), V(x0, y1, z1)]}
        for k, f in F.items():
            if k not in skip:
                self.face(f, colour, part, away=c, **kw)

    def rbox(self, c, s, colour, part=PLAIN, k=0.35, rot=None, **kw):
        """a pillow: a box with rounded (smooth) sides; c centre, s size"""
        me = bmesh.new()
        bmesh.ops.create_cube(me, size=1)
        bmesh.ops.bevel(me, geom=me.edges[:] + me.verts[:], offset=k * 0.5, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
        self.bm(me, colour, part, lambda v: _place(v, c, s, rot), smooth=True, **kw)

    def ellipsoid(self, c, r, colour, part=PLAIN, u=10, v=6, rot=None, **kw):
        me = bmesh.new()
        bmesh.ops.create_uvsphere(me, u_segments=u, v_segments=v, radius=1)
        self.bm(me, colour, part, lambda q: _place(q, c, r, rot), smooth=True, **kw)

    def tube(self, pts, r, colour, part=PLAIN, seg=6, caps=True, **kw):
        """a round bar through pts (r: one radius or one per point)"""
        P = [Vector(p) for p in pts]
        R = r if isinstance(r, (list, tuple)) else [r] * len(P)
        rings = []
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            a = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
            b = d.cross(a)
            rings.append([(p + (a * math.cos(t) + b * math.sin(t)) * R[i], a * math.cos(t) + b * math.sin(t)) for t in (2 * math.pi * k / seg for k in range(seg))])
        for i in range(len(P) - 1):
            mid = (P[i] + P[i + 1]) / 2
            for k in range(seg):
                q = [rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]]
                self.face([x[0] for x in q], colour, part, normals=[x[1] for x in q], away=mid, **kw)
        if caps:
            for e, o in ((0, 1), (-1, -2)):
                self.face([x[0] for x in rings[e]], colour, part, away=P[o], **kw)

    def lathe(self, prof, axis_at, colour, part=PLAIN, seg=24, side=1, sharp=True, **kw):
        """profile [(radius, x)] turned round the x axis at axis_at (y, z); x grows outward (side = +1 right, -1 left)"""
        y0, z0 = axis_at[1], axis_at[2]
        x0 = axis_at[0]
        for (r0, a0), (r1, a1) in zip(prof, prof[1:]):
            nr, na = (a1 - a0), -(r1 - r0)
            l = math.hypot(nr, na) or 1
            nr, na = nr / l, na / l
            for k in range(seg):
                t0, t1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
                q = []
                for (r, a, t) in ((r0, a0, t0), (r0, a0, t1), (r1, a1, t1), (r1, a1, t0)):
                    if r < 1e-6 and q and (q[-1][0] - Vector((x0 + side * a, y0, z0))).length < 1e-9:
                        continue
                    q.append((Vector((x0 + side * a, y0 + r * math.cos(t), z0 + r * math.sin(t))), Vector((side * na, nr * math.cos(t), nr * math.sin(t)))))
                P = [v[0] for v in q]
                N = [v[1] for v in q]
                g = Vector((0, 0, 0))
                for i in range(1, len(P) - 1):
                    g += (P[i] - P[0]).cross(P[i + 1] - P[0])
                if g.dot(N[0]) < 0:
                    P.reverse(); N.reverse()
                self.face(P, colour, part, normals=N, **kw)

    def bm(self, me, colour, part, f=None, smooth=True, **kw):
        if f:
            for v in me.verts:
                v.co = f(v.co)
        me.normal_update()
        for fc in me.faces:
            fc_n = [v.normal.copy() for v in fc.verts] if smooth else None
            self.face([v.co for v in fc.verts], colour, part, normals=fc_n, **kw)
        me.free()

    def add(self, o):
        for a in ("p", "n", "c", "k", "m", "o"):
            getattr(self, a).extend(getattr(o, a))
        self.tri += o.tri


def _place(v, c, s, rot):
    q = Vector((v[0] * s[0], v[1] * s[1], v[2] * s[2]))
    if rot:
        ax, an = rot
        from mathutils import Matrix
        q = Matrix.Rotation(an, 3, ax) @ q
    return q + Vector(c)


# ---------------------------------------------------------------------------------------------------- bodies
class Body:
    """A cage of stations (front to back) x rows (belly to roof, right half; mirrored), smoothed by subdivision."""

    def __init__(self, stations, cell, fit, slots):
        """stations: [(y, [(x, z)] * rows)], the first row on x = 0 below and the last on x = 0 above; cell(i, j) -> slot name of the
        face between stations i, i + 1 and rows j, j + 1 (i = -1 nose cap, i = n - 1 tail cap); fit: (length, width, height, y of the nose, z of the belly)"""
        self.st, self.cell, self.fit, self.slots = stations, cell, fit, slots
        self.names = list(slots)

    def cage(self):
        bm = bmesh.new()
        n = len(self.st[0][1])
        grid = []
        for y, row in self.st:
            r = [bm.verts.new((x, y, z)) for x, z in row]
            l = [r[0]] + [bm.verts.new((-x, y, z)) for x, z in row[1:-1]] + [r[-1]]
            grid.append((r, l))
        self.crease = []

        def f(vs, slot):
            vs = [v for i, v in enumerate(vs) if v not in vs[:i]]
            if len(vs) < 3:
                return
            fc = bm.faces.new(vs)
            fc.material_index = self.names.index(slot)
        for i in range(len(grid) - 1):
            (r0, l0), (r1, l1) = grid[i], grid[i + 1]
            for j in range(n - 1):
                s = self.cell(i, j)
                f([r0[j], r1[j], r1[j + 1], r0[j + 1]], s)
                f([l0[j], l0[j + 1], l1[j + 1], l1[j]], s)
        for g, i in ((grid[0], -1), (grid[-1], len(grid) - 1)):
            r, l = g
            for j in range(n - 1):
                q = [r[j], r[j + 1], l[j + 1], l[j]]
                f(q if i == -1 else q[::-1], self.cell(i, j))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        return bm

    def build(self, level, cutters=(), sharp=38):
        """-> bpy mesh (evaluated), material_index = slot"""
        bm = self.cage()
        if level:
            through(bm)
        me = bpy.data.meshes.new("cage")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("body", me)
        bpy.context.collection.objects.link(ob)
        for nme in self.names:
            me.materials.append(mat_of(nme))
        if level:
            m = ob.modifiers.new("s", "SUBSURF")
            m.levels = m.render_levels = level
            m.boundary_smooth = "PRESERVE_CORNERS"
        me = bake(ob)
        # the subdivided skin shrinks inside its cage: back to the exact size
        L, W, H, nose, belly = self.fit
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        lo, hi = co.min(0), co.max(0)
        co[:, 0] *= W / 2 / hi[0]
        co[:, 1] = nose - L + (co[:, 1] - lo[1]) * L / (hi[1] - lo[1])
        co[:, 2] = belly + (co[:, 2] - lo[2]) * (H - belly) / (hi[2] - lo[2])
        me.vertices.foreach_set("co", co.reshape(-1))
        me.update()
        ob = bpy.data.objects.new("body2", me)
        bpy.context.collection.objects.link(ob)
        self.skin = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons])
        if cutters:
            # every arch in one cutter: a chain of booleans lost the later ones
            cm = bmesh.new()
            for c in cutters:
                q = cylinder(*c)
                cm.from_mesh(q.data)
                bpy.data.objects.remove(q)
            for f in cm.faces:
                f.material_index = self.names.index("well")
            cd = bpy.data.meshes.new("cut")
            cm.to_mesh(cd); cm.free()
            for nme in self.names:
                cd.materials.append(mat_of(nme))
            cu = bpy.data.objects.new("cut", cd)
            bpy.context.collection.objects.link(cu)
            m = ob.modifiers.new("b", "BOOLEAN")
            m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = cu; m.use_hole_tolerant = True
            try:
                m.material_mode = "INDEX"
            except Exception:
                pass
        me = bake(ob)
        me.set_sharp_from_angle(angle=math.radians(sharp))
        return me

    def emit(self, me, out, only=None, but=(), push=0.0, flip=False, keep=None, colour=None, part=None):
        """copy the baked skin's faces into `out` (slots `only`, not `but`), pushed inward / flipped for linings"""
        nrm = [Vector(c.vector) for c in me.corner_normals]
        for p in me.polygons:
            s = self.names[p.material_index]
            if (only and s not in only) or s in but:
                continue
            if keep and not keep(p.center):
                continue
            c, k = self.slots[s]
            idx = list(p.loop_indices)
            P = [me.vertices[me.loops[i].vertex_index].co - nrm[i] * push for i in idx]
            N = [nrm[i] for i in idx]
            if flip:
                P.reverse(); N = [-q for q in reversed(N)]
            for tri in tessellate(P):
                tp = [P[i] for i in tri]
                if (tp[1] - tp[0]).cross(tp[2] - tp[0]).length < 1e-9:
                    continue
                for i in tri:
                    out.corner(P[i], N[i], lin(colour or c), k if part is None else part, STILL, (0, 0, 0))
                out.tri += 1

    def cast(self, o, d):
        h, n, _, _ = self.skin.ray_cast(Vector(o), Vector(d).normalized(), 30)
        return (h, n) if h else (None, None)

    def side(self, y, z, sgn=1):
        return self.cast((sgn * 5, y, z), (-sgn, 0, 0))

    def ribbon(self, out, pts, w, colour, part=PLAIN, lift=0.0025, cast=None, step=0.12, both=True):
        """a thin line (panel gap, seal, trim) laid on the skin; pts in the cast's plane: (y, z) from the side"""
        for sgn in ((1, -1) if both else (1,)):
            C = cast or (lambda a, b: self.side(a, b, sgn))
            S = []
            for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
                l = math.hypot(a1 - a0, b1 - b0)
                k = max(1, int(l / step))
                for i in range(k):
                    S.append((a0 + (a1 - a0) * i / k, b0 + (b1 - b0) * i / k))
            S.append(pts[-1])
            H = [C(*s) for s in S]
            prev = None
            for i, (h, n) in enumerate(H):
                if h is None:
                    prev = None; continue
                q = H[min(i + 1, len(H) - 1)][0] or h
                r = H[max(i - 1, 0)][0] or h
                d = (q - r)
                if d.length < 1e-6:
                    prev = None; continue
                a = d.normalized().cross(n).normalized() * (w / 2)
                cur = (h + n * lift + a, h + n * lift - a, n)
                if prev:
                    out.face([prev[0], prev[1], cur[1], cur[0]], colour, part, normals=[prev[2], prev[2], cur[2], cur[2]], away=(prev[0] + cur[0]) / 2 - n)
                prev = cur

    def patch(self, out, corners, colour, part=PLAIN, nu=4, nv=3, lift=0.006, cast=None, both=True, round_=0.0):
        """a lamp or grille laid on the skin: corners (4) in the cast's plane, u along the first edge"""
        for sgn in ((1, -1) if both else (1,)):
            C = cast(sgn)
            G = []
            for j in range(nv + 1):
                row = []
                for i in range(nu + 1):
                    u, v = i / nu, j / nv
                    if round_:
                        # corners eased toward a super-ellipse
                        a, b = 2 * u - 1, 2 * v - 1
                        k = 1 - round_ * (a * a) * (b * b)
                        u, v = (a * k + 1) / 2, (b * k + 1) / 2
                    A = [corners[0][k] * (1 - u) + corners[1][k] * u for k in (0, 1)]
                    B = [corners[3][k] * (1 - u) + corners[2][k] * u for k in (0, 1)]
                    row.append(C(A[0] * (1 - v) + B[0] * v, A[1] * (1 - v) + B[1] * v))
                G.append(row)
            for j in range(nv):
                for i in range(nu):
                    q = [G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]]
                    if any(x[0] is None for x in q):
                        continue
                    P = [x[0] + x[1] * lift for x in q]
                    mid = sum(P, Vector()) / 4
                    if max((p - mid).length for p in P) > 0.6:
                        continue
                    out.face(P, colour, part, normals=[x[1] for x in q], away=mid - sum((x[1] for x in q), Vector()))


def through(bm, k=0.8, most=0.09):
    """move the cage out so that the smoothed skin passes (nearly) through the points as given, not well inside them"""
    vs = list(bm.verts)
    nb = {v: ([e.other_vert(v) for e in v.link_edges], [(f, len(f.verts)) for f in v.link_faces]) for v in vs}

    def limit(v):
        es, fs = nb[v]
        n = len(es)
        if len(fs) != n or n < 3:
            return v.co.copy()
        q = Vector((0, 0, 0))
        for f, m in fs:  # Catmull-Clark: the vertex, the edge neighbours, the face centres
            q += sum((w.co for w in f.verts), Vector()) / m
        e = sum((w.co for w in es), Vector())
        # one smoothing step, then its limit: near enough for the iteration to settle
        F, R = q / n, (e / n + v.co) / 2
        return (F + 2 * R + (n - 3) * v.co) / n
    want = {v: v.co.lerp(limit(v), 1 - k) for v in vs}
    first = {v: v.co.copy() for v in vs}
    for _ in range(10):
        step = {v: want[v] - limit(v) for v in vs}
        for v in vs:
            d = v.co + step[v] * 0.8 - first[v]
            if d.length > most:
                d *= most / d.length
            v.co = first[v] + d


def tessellate(P):
    from mathutils.geometry import tessellate_polygon
    if len(P) == 3:
        return [(0, 1, 2)]
    if len(P) == 4:
        return [(0, 1, 2), (0, 2, 3)] if (P[0] - P[2]).length <= (P[1] - P[3]).length else [(0, 1, 3), (1, 2, 3)]
    n = Vector((0, 0, 0))
    for i in range(1, len(P) - 1):
        n += (P[i] - P[0]).cross(P[i + 1] - P[0])
    T = []
    for t in tessellate_polygon([P]):
        g = (P[t[1]] - P[t[0]]).cross(P[t[2]] - P[t[0]])
        T.append(tuple(t) if g.dot(n) >= 0 else tuple(reversed(t)))
    return T


_mats = {}


def mat_of(name):
    if name not in _mats:
        _mats[name] = bpy.data.materials.new(name)
    return _mats[name]


def cylinder(a, b, r, seg):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=1)
    A, B = Vector(a), Vector(b)
    d = (B - A)
    q = d.to_track_quat("Z", "Y")
    for v in bm.verts:
        v.co = (A + B) / 2 + q @ Vector((v.co.x, v.co.y, v.co.z * d.length))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("cyl")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("cyl", me)
    bpy.context.collection.objects.link(ob)
    return ob


def bake(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    return bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)


def wheel(out, x, y, r, width, side, motion, lod, truck=False):
    """a wheel whose outer face is at x (side +1 right, -1 left), turning about (x, y, r)"""
    pv = (x - side * width / 2, y, r)
    kw = dict(motion=motion, pivot=pv)
    w = width
    c = (x - side * w, y, r)  # profile x measured outward from the inner face
    if lod == 0:
        out.lathe([(r * 0.62, 0.0), (r * 0.94, 0.0), (r, w * 0.1), (r, w * 0.9), (r * 0.94, w * 0.985), (r * 0.7, w), (r * 0.66, w * 0.93)], c, RUBBER, seg=26, side=side, **kw)
        rr = r * 0.67
        if truck:
            out.lathe([(rr, w * 0.93), (rr * 0.9, w * 0.8), (rr * 0.62, w * 0.62), (rr * 0.45, w * 0.66), (rr * 0.42, w * 0.95), (0, w * 0.98)], c, "#8f9398", CHROME, seg=20, side=side, **kw)
            for k in range(8):
                a = 2 * math.pi * k / 8
                p = Vector((x - side * w * 0.33, y + math.cos(a) * rr * 0.55, r + math.sin(a) * rr * 0.55))
                out.tube([p, p + Vector((side * 0.035, 0, 0))], 0.016, "#c3c6ca", CHROME, seg=5, **kw)
        else:
            out.lathe([(rr, w * 0.93), (rr * 0.93, w * 0.9), (rr * 0.9, w * 0.45), (0.0, w * 0.42)], c, "#202226", seg=26, side=side, **kw)
            out.lathe([(rr * 0.7, w * 0.44), (rr * 0.66, w * 0.5), (0.0, w * 0.5)], c, "#6d6f73", CHROME, seg=16, side=side, **kw)
            for k in range(5):
                a = 2 * math.pi * k / 5
                u = Vector((0, math.cos(a), math.sin(a)))
                v = Vector((0, -math.sin(a), math.cos(a)))
                o = Vector((x - side * w, y, r))
                X = lambda t: Vector((side * w * t, 0, 0))
                for s in (-1, 1):  # each spoke splits in two
                    a0, a1 = o + X(0.86) + u * rr * 0.12 + v * rr * 0.02 * s, o + X(0.93) + u * rr * 0.97 + v * rr * 0.16 * s
                    h0, h1 = v * rr * 0.12 * s, v * rr * 0.17 * s
                    out.face([a0, a1, a1 + h1, a0 + h0], RIM, CHROME, away=o, **kw)
                    for p, q in ((a0, a1), (a0 + h0, a1 + h1)):
                        out.face([p, q, q - X(0.22), p - X(0.22)], "#6f7378", CHROME, away=(a0 + a1 + h0) / 2 + (h0 * 0.5), **kw)
            out.lathe([(rr * 0.24, w * 0.8), (rr * 0.22, w * 0.93), (0.0, w * 0.95)], c, RIM, CHROME, seg=10, side=side, **kw)
            out.lathe([(rr * 1.0, w * 0.93), (rr * 0.93, w * 0.96), (rr * 0.92, w * 0.8)], c, RIM, CHROME, seg=26, side=side, **kw)
    else:
        seg = 12
        out.lathe([(r * 0.5, w * 0.1), (r, w * 0.12), (r, w * 0.94), (r * 0.66, w)], c, RUBBER, seg=seg, side=side, **kw)
        # hub, with alternating shade so that the turning shows
        for k in range(10):
            a0, a1 = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
            q = [Vector((x, y, r))] + [Vector((x, y + math.cos(a) * r * 0.66, r + math.sin(a) * r * 0.66)) for a in (a0, a1)]
            out.face(q, RIM if k % 2 else "#4b4e53", CHROME, away=(x - side, y, r), **kw)


def person(out, x, y, seat, lod, wheel_y=None):
    """a seated driver: hips at (x, y, seat)"""
    if lod:
        out.rbox((x, y - 0.05, seat + 0.3), (0.42, 0.24, 0.56), "#ffffff", SHIRT, k=0.5)
        out.ellipsoid((x, y + 0.01, seat + 0.72), (0.085, 0.1, 0.125), "#ffffff", SKIN, u=6, v=4)
        out.ellipsoid((x, y - 0.018, seat + 0.755), (0.094, 0.105, 0.115), "#ffffff", HAIR, u=6, v=4)
        return
    out.ellipsoid((x, y - 0.03, seat + 0.27), (0.2, 0.135, 0.33), "#ffffff", SHIRT, u=12, v=8)
    out.ellipsoid((x, y - 0.03, seat + 0.45), (0.23, 0.1, 0.12), "#ffffff", SHIRT, u=12, v=6)
    out.tube([(x, y - 0.02, seat + 0.52), (x, y + 0.0, seat + 0.64)], 0.052, "#ffffff", SKIN, seg=8, caps=False)
    out.ellipsoid((x, y + 0.02, seat + 0.725), (0.077, 0.096, 0.118), "#ffffff", SKIN, u=12, v=8)
    out.ellipsoid((x, y + 0.112, seat + 0.71), (0.014, 0.022, 0.02), "#ffffff", SKIN, u=6, v=4)
    out.ellipsoid((x, y - 0.012, seat + 0.758), (0.088, 0.104, 0.108), "#ffffff", HAIR, u=12, v=8)
    if wheel_y:
        for s in (-1, 1):
            sh, el, ha = (x + s * 0.21, y, seat + 0.46), (x + s * 0.27, y + 0.2, seat + 0.24), (x + s * 0.15, wheel_y - 0.02, seat + 0.36)
            out.tube([sh, el], [0.058, 0.045], "#ffffff", SHIRT, seg=7)
            out.tube([el, ha], [0.045, 0.033], "#ffffff", SHIRT, seg=7)
            out.ellipsoid(ha, (0.04, 0.05, 0.04), "#ffffff", SKIN, u=6, v=4)
        for s in (-1, 1):
            out.tube([(x + s * 0.1, y + 0.02, seat + 0.05), (x + s * 0.12, y + 0.42, seat + 0.13)], [0.08, 0.065], "#2b3244", seg=7)


def steering(out, x, y, z, r=0.185, tilt=0.45):
    seg = 14
    P = []
    for k in range(seg + 1):
        a = 2 * math.pi * k / seg
        P.append((x + math.cos(a) * r, y + math.sin(a) * r * math.sin(tilt), z + math.sin(a) * r * math.cos(tilt)))
    out.tube(P, 0.014, BLACK, seg=4, caps=False)
    out.tube([(x - r, y, z), (x, y + 0.03, z), (x + r, y, z)], 0.016, BLACK, seg=4)
    out.tube([(x, y + 0.02, z), (x, y + 0.25, z - 0.1)], 0.025, BLACK, seg=5)


def seat(out, x, y, z, w=0.5, colour=SEAT, head=True):
    out.rbox((x, y + 0.24, z - 0.03), (w, 0.52, 0.17), colour, k=0.5)
    out.rbox((x, y - 0.1, z + 0.3), (w, 0.15, 0.66), colour, k=0.6, rot=("X", 0.2))
    if head:
        out.rbox((x, y - 0.19, z + 0.7), (w * 0.5, 0.1, 0.17), colour, k=0.7)
