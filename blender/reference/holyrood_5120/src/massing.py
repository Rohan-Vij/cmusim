# 5120 Holyrood Rd (OSM way/544174207) massing for CMU Sim. CMU-owned estate house (1915, brick, Georgian revival).
# Re-runnable; rebuilds HOLYROOD_5120 > HOLYROOD_5120_MASSING, runs the lidar check and saves the .blend:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/holyrood_5120.blend \
#       --python blender/reference/holyrood_5120/src/massing.py
# Every number is measured from the USGS 3DEP 2024 lidar points in blender/reference/holyrood_5120/ref.json
# (src/prof.py writes src/_pts.npy = the points in grid G with h = z - 47.0; src/fmap.py / hmap.py print height maps,
# src/dem.py the bare earth; NOTES.md has the tables).
# Frames:
#   W = world (X east, Y north, Z = NAVD88 - 272).
#   G = building grid: origin O = (562.0, 40.0), rotated TH = -13.2 deg (the OSM outline and the lidar walls agree):
#       u = dx cos + dy sin (+u = ESE, along the long axis), v = -dx sin + dy cos (+v = NNE, toward Holyrood Rd, the
#       entrance front). All heights are h = z - 47.0; Z = 47.0 + h.
# Building (Google 3D obliques, 8 headings): a two-storey red-brick Georgian-revival house. Main block 25.1 x 16.7 m
# with a slate hipped roof truncated to a flat deck (HVAC on it), a white box cornice, three hipped dormers on each
# long side and four big brick chimneys; the garden (SSW) front has two shallow end pavilions with a one-storey
# white flat-roofed garden room (conservatory) between them; the Holyrood Rd (NNE) front has a central white portico.
# A lower two-storey brick service wing with hipped roofs (L-shaped) on the ESE, a paved terrace at grade south of it
# with a narrow canopy along the main block's E wall, a one-storey flat link, a low hip-roofed garage (doors NNE) and
# a two-storey hip-roofed SE pavilion on the falling ground. A small hip-roofed gazebo/carport stands NE of the garage.
import json
import math

import bpy
import bmesh

ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
SLUG, TOP, COLL = "holyrood_5120", "HOLYROOD_5120", "HOLYROOD_5120_MASSING"

OX, OY, TH = 562.0, 40.0, -13.2
_c, _s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
H0 = 47.0


def G(u, v):
    """grid G -> world xy"""
    return (OX + u * _c - v * _s, OY + u * _s + v * _c)


def Z(h):
    return H0 + h


# ---------------- measured lines (grid G, heights h above 47.0) ----------------
# Main block walls (wall-return stacks h 1.5-6 m, medians): W u -20.45 (304 returns), N v 5.72 (242), S of the end
#   pavilions v -10.95 (192), E u 4.65 (the roof slope reaches the cornice at 4.65 and the cornice edge is 5.30 like
#   the W side; the returns at 4.6-5.7 / h 3.8 are the canopy below). Central recess between the end pavilions: the
#   recess roof slope (fit a 6.97 + 0.98 d from v -8.3) puts the wall at v -7.80; the pavilions' inner walls are 0.6 m
#   inside their cornice edges (u -13.45 / -2.75): u -14.05 and -2.15. Symmetry axis u -7.9 (chimneys, dormers).
MW, ME, MN, MS, MREC = -20.45, 4.65, 5.72, -10.95, -7.80
BAY_W_IN, BAY_E_IN = -14.05, -2.15
# Box cornice: flat at h 7.2, 0.6 m out from the walls (W edge -21.05, E 5.30, N 6.32, S -11.55); fascia ~0.35.
CORNICE_H, CORNICE_O, CORNICE_D = 7.20, 0.60, 0.35
# Roof slopes (robust line fits h = a + p d, d = distance in from the wall line): N a 7.46 p 0.961 (409 returns,
#   median |res| 0.036), W 7.45 / 0.986, E 7.54 / 0.956, S bays 7.46-7.66 / 0.85-0.91, recess 0.98.
#   Deck (flat, membrane, HVAC on it) p50 10.90 (p25 10.84, p75 11.00).
ROOF_E, ROOF_P, DECK_H = 7.46, 0.96, 10.90

# Dormers (returns > roof plane + 0.35): N u -13.50..-11.69 / -8.80..-7.02 / -4.18..-2.36, v 4.20..5.60;
#   S u -12.13..-10.40 / -8.66..-6.95 / -5.25..-3.54, v -7.72..-6.27; tops p50 9.27, max 9.35-9.50 (low hipped tops).
DORMER_N_U = (-12.60, -7.91, -3.27)
DORMER_S_U = (-11.27, -7.81, -4.40)
DORMER_HW = 0.85            # half width of the dormer cheeks (roof 0.1 wider)
DORMER_N_FACE, DORMER_S_FACE = 5.45, -7.62
DORMER_EAVE, DORMER_TOP = 9.05, 9.38

# Chimneys (cap returns, extents + 0.05): top h p50 12.57-12.65.
CHIMNEYS = {
    "M_Chimney_W": (-20.75, -19.42, 0.98, 3.28, 12.62),
    "M_Chimney_E": (3.59, 4.92, 1.14, 3.42, 12.65),
    "M_Chimney_SW": (-14.77, -13.22, -6.77, -4.40, 12.64),
    "M_Chimney_SE": (-2.41, -1.00, -6.69, -4.37, 12.60),
    "M_Vent_SW": (-14.23, -13.57, -3.98, -2.98, 12.20),       # a smaller stack / vent beside the SW chimney
    "M_Chimney_EW": (9.23, 10.66, 2.83, 4.41, 11.45),         # service-wing chimney
}

# North portico (flat white entablature roof): returns h 3.95-4.06 at u -10.66..-6.06, v to 7.42.
PORTICO = (-10.60, -6.10, MN, 7.42, 3.45, 4.03)
# Garden room / conservatory (flat roof h 3.91 p50, edge band 4.0-4.1): roof edges u -14.25..-1.25, v -15.95.
CONS_WALL = (-14.00, -1.50, -15.70, MREC)
CONS_ROOF = (-14.25, -1.25, -15.95, MREC, 3.62, 3.92)
# Canopy along the main block's E wall over the terrace: returns h 3.86 (p10 3.74 p90 3.97), u 4.65..5.79, v -6.45..-0.1.
CANOPY = (ME, 5.80, -6.45, -0.10, 3.62, 3.88)

# Service wing (two-storey brick, hipped). Walls (returns): N 11.00, S 0.99 (W part), E 14.63, N of the E part 9.24,
#   S of the E part ~2.7 (terrace edge, OSM 2.15 + the link roof); W 3.9 (against the main block).
#   Eaves h 6.0 (soffit 5.75), 0.4 m overhang: W part eave rect u 3.5..10.5, v 0.6..11.4 (ridge along v at u 7.0, h 8.7-8.9
#   measured); E part eave rect u 3.5..15.0, v 2.3..9.65 (ridge along u at v 6.0, h 8.8 measured). Pitch 0.78.
EW_POLY = [(3.90, 0.99), (10.10, 0.99), (10.10, 2.70), (14.63, 2.70), (14.63, 9.24), (10.10, 9.24), (10.10, 11.00),
           (3.90, 11.00)]
EW_SOFFIT, EW_EAVE, EW_P = 5.75, 6.00, 0.78
EW_ROOFS = {"M_EastWing_Roof_W": (3.50, 10.50, 0.60, 11.40), "M_EastWing_Roof_E": (3.50, 15.00, 2.30, 9.65)}

# One-storey flat link along the terrace's N side (h 2.5-2.8, sd 0) and the wall / parapet at v 1.55-1.9 (h 3.5-3.7).
LINK_POLY = [(10.10, 0.10), (22.60, 0.10), (22.60, 1.55), (14.63, 1.55), (14.63, 2.70), (10.10, 2.70)]
LINK_H = 2.75
LINK_WALL = (15.30, 22.60, 1.55, 1.90, 3.60)
# Garage (doors face NNE): low hipped roof, eave h 2.0 at u 15.0 / 22.7 / v 6.6, apex area h 3.4-3.6 at u 18.5-20.0,
#   v 2.0-3.0, slopes 0.33-0.4; the S side meets the link wall.
GARAGE_WALL = (14.63, 22.40, 1.90, 6.30)
GARAGE_ROOF = (15.00, 22.70, 1.90, 6.60, 1.80, 2.00, (18.60, 20.00, 2.50, 2.50, 3.50))
# SE pavilion (two storeys on the falling ground): eave h 4.75 at u 16.0 / 23.2, v -6.3 / -0.1; ridge u 19.1..20.1 at
#   v -3.2, h 5.9 (pitch 0.37).
PAV_WALL = (16.30, 22.90, -6.00, -0.40)
PAV_ROOF = (16.00, 23.20, -6.30, -0.10, 4.50, 4.75)
PAV_TOP = 5.90
# Low flat roof S of the pavilion (h 2.7, sd 0 at u 16.3..20.0, v -8.0..-6.0): porch / deck roof, uncertain.
PAV_PORCH = (16.30, 20.00, -8.00, -6.00, 2.72)
# Gazebo / carport NE of the garage (roof returns h 2.5-3.0 at u 12.0-13.5, v 12.0-15.0; DSM cells h > 2.5 cover
#   u ~11.5-14.5, v ~12-15.3). Sparse returns: plan approximate.
GAZEBO = (11.50, 14.50, 12.00, 15.20, 1.90, 2.05, 3.00)

# Rooftop HVAC row on the deck (returns h 11.4-12.0, p50 11.58 at u -9.05..-3.04, v -2.55..-1.16; four round fan units
#   in the top view): one block at its median height; the facade pass splits it into units.
HVAC = (-9.05, -3.05, -2.60, -1.15, 11.60)
# Not modelled (NOTES.md): the small skylight boxes and a low unit (h 11.1-11.3) on the deck, the trees
#   NW of the main block, at the NE corner (u -0.5..2.5, v 7-10.5) and E / SE of the pavilion, the terrace parapets.

# =====================================================================================================
ref = json.load(open(ROOT + f"/blender/reference/{SLUG}/ref.json"))
dem = ref["dem"]
NX, NY, X0, Y0, C = dem["nx"], dem["ny"], dem["x0"], dem["y0"], dem["cell"]
DZ = dem["z"]


def dem_at(x, y):
    i = min(max(int(round((x - X0) / C)), 0), NX - 1)
    j = min(max(int(round((y - Y0) / C)), 0), NY - 1)
    return DZ[j * NX + i]


def ring_ground(u0, u1, v0, v1, off=1.0):
    out = []
    for k in range(21):
        t = k / 20
        for (u, v) in ((u0 - off, v0 + (v1 - v0) * t), (u1 + off, v0 + (v1 - v0) * t),
                       (u0 + (u1 - u0) * t, v0 - off), (u0 + (u1 - u0) * t, v1 + off)):
            out.append(dem_at(*G(u, v)))
    return out


def base_h(u0, u1, v0, v1):
    """base as a height: 0.3 m under the lowest bare earth 1 m outside the rectangle"""
    return round(min(ring_ground(u0, u1, v0, v1)) - 0.3 - H0, 2)


parent = bpy.data.collections.get(TOP)
if parent is None:
    parent = bpy.data.collections.new(TOP)
    bpy.context.scene.collection.children.link(parent)
coll = bpy.data.collections.get(COLL)
if coll is None:
    coll = bpy.data.collections.new(COLL)
    parent.children.link(coll)
for o in list(coll.objects):
    me = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0:
        bpy.data.meshes.remove(me)

MATS = {
    "MAT_BrickRed": ((0.36, 0.14, 0.10, 1), 0.9, 0.0),         # walls, chimneys: red brick (dark red-brown)
    "MAT_Slate": ((0.20, 0.21, 0.23, 1), 0.8, 0.0),            # hipped roofs: dark grey slate
    "MAT_TrimWhite": ((0.86, 0.86, 0.83, 1), 0.7, 0.0),        # cornices, portico, dormer faces, garden room
    "MAT_RoofMembrane": ((0.30, 0.30, 0.31, 1), 0.9, 0.0),     # flat deck and flat roofs
    "MAT_DarkBronze": ((0.12, 0.10, 0.08, 1), 0.45, 0.6),      # shared: dark doors, shutters, the carport canopy
}
for n, (col, rough, met) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = col
    m.use_backface_culling = True
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = met

built = []


class Mesh:
    """bmesh builder in grid coordinates with vertex sharing (exact keys) and degenerate-face skipping"""

    def __init__(self, mats):
        self.bm = bmesh.new()
        self.vs = {}
        self.mats = mats

    def v(self, u, v, h):
        k = (round(u, 4), round(v, 4), round(h, 4))
        if k not in self.vs:
            self.vs[k] = self.bm.verts.new((*G(u, v), Z(h)))
        return self.vs[k]

    def face(self, pts, mi=0):
        vs = []
        for p in pts:
            x = self.v(*p)
            if not vs or vs[-1] is not x:
                vs.append(x)
        while len(vs) > 1 and vs[0] is vs[-1]:
            vs.pop()
        if len(set(vs)) < 3 or len(set(vs)) != len(vs):
            return
        f = self.bm.faces.new(vs)
        f.material_index = mi

    def prism(self, poly, h0, h1, side=0, top=0, bot=0):
        """closed vertical prism; poly counter-clockwise [(u, v), ...]"""
        n = len(poly)
        self.face([(u, v, h0) for u, v in poly[::-1]], bot)
        self.face([(u, v, h1) for u, v in poly], top)
        for i in range(n):
            (ua, va), (ub, vb) = poly[i], poly[(i + 1) % n]
            self.face([(ua, va, h0), (ub, vb, h0), (ub, vb, h1), (ua, va, h1)], side)

    def box(self, u0, u1, v0, v1, h0, h1, side=0, top=0):
        self.prism([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], h0, h1, side, top, side)

    def hip(self, u0, u1, v0, v1, hb, he, p=None, cap=None, top=None, slope=0, edge=1, deck=None, bot=1):
        """closed hipped volume over the rectangle u0..u1 x v0..v1: bottom at hb, vertical sides up to the eave line he,
        then four slopes of pitch p up to a ridge (or a flat deck at cap). top=(ua, ub, va, vb, ht) overrides the
        ridge/deck rectangle (ua == ub or va == vb gives a ridge, both a point)."""
        if top is None:
            a, b = (u1 - u0) / 2, (v1 - v0) / 2
            d = min(a, b) if cap is None else min((cap - he) / p, a, b)
            top = (u0 + d, u1 - d, v0 + d, v1 - d, he + p * d)
        ua, ub, va, vb, ht = top
        e = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        t = [(ua, va), (ub, va), (ub, vb), (ua, vb)]
        self.face([(u, v, hb) for u, v in e[::-1]], bot)
        for i in range(4):
            j = (i + 1) % 4
            self.face([(*e[i], hb), (*e[j], hb), (*e[j], he), (*e[i], he)], edge)
            self.face([(*e[i], he), (*e[j], he), (*t[j], ht), (*t[i], ht)], slope)
        self.face([(u, v, ht) for u, v in t], slope if deck is None else deck)

    def finish(self, name):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(bpy.data.materials[m])
        ob = bpy.data.objects.new(name, me)
        zs = [v.co.z for v in me.vertices]
        ob["z_base"], ob["z_top"] = round(min(zs), 2), round(max(zs), 2)
        coll.objects.link(ob)
        built.append((name, round(min(zs), 2), round(max(zs), 2), len(me.polygons)))
        return ob


# ---------------- main block ----------------
hb_main = base_h(MW, ME, MS, MN)
main_poly = [(MW, MS), (BAY_W_IN, MS), (BAY_W_IN, MREC), (BAY_E_IN, MREC), (BAY_E_IN, MS), (ME, MS), (ME, MN),
             (MW, MN)]
m = Mesh(["MAT_BrickRed"])
m.prism(main_poly, hb_main, CORNICE_H)
m.finish("M_Main_Body")

o = CORNICE_O
cor_poly = [(MW - o, MS - o), (BAY_W_IN + o, MS - o), (BAY_W_IN + o, MREC - o), (BAY_E_IN - o, MREC - o),
            (BAY_E_IN - o, MS - o), (ME + o, MS - o), (ME + o, MN + o), (MW - o, MN + o)]
m = Mesh(["MAT_TrimWhite"])
m.prism(cor_poly, CORNICE_H - CORNICE_D, CORNICE_H)
m.finish("M_Main_Cornice")

# hipped roof = union of three hipped volumes over the wall rectangles (their intersections form the valleys):
#   the main rectangle (to the recess wall) truncated at the deck, and the two end pavilions (full depth).
m = Mesh(["MAT_Slate", "MAT_TrimWhite", "MAT_RoofMembrane"])
m.hip(MW, ME, MREC, MN, CORNICE_H, ROOF_E, ROOF_P, cap=DECK_H, deck=2)
m.finish("M_Main_Roof")
m = Mesh(["MAT_Slate", "MAT_TrimWhite"])
m.hip(MW, BAY_W_IN, MS, MN, CORNICE_H, ROOF_E, ROOF_P)
m.finish("M_Main_Roof_BayW")
m = Mesh(["MAT_Slate", "MAT_TrimWhite"])
m.hip(BAY_E_IN, ME, MS, MN, CORNICE_H, ROOF_E, ROOF_P)
m.finish("M_Main_Roof_BayE")


def roof_n(v):
    return ROOF_E + ROOF_P * (MN - v)


def roof_s(v):
    return ROOF_E + ROOF_P * (v - MREC)


# dormers: cheeks + face (white) and a white segmental barrel roof running back into the main slope (export pass,
#   review defect 1: Google 3D shows white dormers with curved segmental-arch tops, not slate hips). Spring h 9.00,
#   crown h 9.40 (lidar tops p50 9.27, max 9.35-9.50), 0.1 m overhang at the cheeks and the face.
DORMER_SPRING, DORMER_CROWN, DORMER_SEG = 9.00, 9.40, 12


def barrel(m, uc, va, vb, hw, hb, hs, hc, n=DORMER_SEG, mi=0):
    """closed segmental barrel along v (va..vb) over uc +- hw: flat bottom at hb, vertical fascia to the spring hs,
    then a circular segment to the crown hc"""
    r = (hw * hw + (hc - hs) ** 2) / (2 * (hc - hs))
    hcen = hc - r
    a0 = math.asin(hw / r)
    arc = [(uc + r * math.sin(-a0 + 2 * a0 * k / n), hcen + r * math.cos(-a0 + 2 * a0 * k / n)) for k in range(n + 1)]
    prof = [(uc - hw, hb), (uc + hw, hb)] + arc[::-1]          # counter-clockwise in (u, h)
    for vv in (va, vb):
        m.face([(u, vv, h) for u, h in prof], mi)
    k = len(prof)
    for i in range(k):
        (ua, ha), (ub, hb_) = prof[i], prof[(i + 1) % k]
        m.face([(ua, va, ha), (ub, va, hb_), (ub, vb, hb_), (ua, vb, ha)], mi)


for i, uc in enumerate(DORMER_N_U):
    m = Mesh(["MAT_TrimWhite"])
    back = MN - (DORMER_CROWN + 0.1 - ROOF_E) / ROOF_P
    m.box(uc - DORMER_HW, uc + DORMER_HW, back, DORMER_N_FACE, roof_n(DORMER_N_FACE) - 0.3, DORMER_EAVE - 0.1)
    barrel(m, uc, back, DORMER_N_FACE + 0.1, DORMER_HW + 0.1, DORMER_EAVE - 0.1, DORMER_SPRING, DORMER_CROWN)
    m.finish(f"M_Dormer_N{i + 1}")
for i, uc in enumerate(DORMER_S_U):
    m = Mesh(["MAT_TrimWhite"])
    back = MREC + (DORMER_CROWN + 0.1 - ROOF_E) / ROOF_P
    m.box(uc - DORMER_HW, uc + DORMER_HW, DORMER_S_FACE, back, roof_s(DORMER_S_FACE) - 0.3, DORMER_EAVE - 0.1)
    barrel(m, uc, DORMER_S_FACE - 0.1, back, DORMER_HW + 0.1, DORMER_EAVE - 0.1, DORMER_SPRING, DORMER_CROWN)
    m.finish(f"M_Dormer_S{i + 1}")

for name, (u0, u1, v0, v1, ht) in CHIMNEYS.items():
    m = Mesh(["MAT_BrickRed"])
    m.box(u0, u1, v0, v1, 6.95 if "EW" not in name else 5.9, ht)
    m.finish(name)

hu0, hu1, hv0, hv1, hh = HVAC
# export pass (review defect 5): a low plinth here; facades.py stands the four free-standing round fan units on it
#   (visual-only octagons in the trim) and adds the white roof hatches
HVAC_PLINTH = DECK_H + 0.45
m = Mesh(["MAT_RoofMembrane"])
m.box(hu0, hu1, hv0, hv1, DECK_H - 0.1, HVAC_PLINTH)
m.finish("M_Deck_HVAC")

# portico roof slab (columns: facade pass)
pu0, pu1, pv0, pv1, ph0, ph1 = PORTICO
m = Mesh(["MAT_TrimWhite", "MAT_RoofMembrane"])
m.box(pu0, pu1, pv0 - 0.1, pv1, ph0, ph1, side=0, top=1)
m.finish("M_Portico_Roof")

# garden room / conservatory
cu0, cu1, cv0, cv1 = CONS_WALL
m = Mesh(["MAT_TrimWhite", "MAT_RoofMembrane"])
m.box(cu0, cu1, cv0, cv1 + 0.1, base_h(cu0, cu1, cv0, cv1 - 3.0), CONS_ROOF[4])
ru0, ru1, rv0, rv1, rh0, rh1 = CONS_ROOF
m.box(ru0, ru1, rv0, rv1 + 0.1, rh0, rh1, side=0, top=1)
m.finish("M_Conservatory")

# canopy over the terrace along the E wall
au0, au1, av0, av1, ah0, ah1 = CANOPY
m = Mesh(["MAT_TrimWhite", "MAT_RoofMembrane"])
m.box(au0 - 0.1, au1, av0, av1, ah0, ah1, side=0, top=1)
m.finish("M_Canopy_E")

# ---------------- service wing ----------------
hb_ew = base_h(3.9, 14.63, 0.99, 11.0)
m = Mesh(["MAT_BrickRed"])
m.prism(EW_POLY, hb_ew, EW_SOFFIT + 0.02)
m.finish("M_EastWing_Body")
for name, (u0, u1, v0, v1) in EW_ROOFS.items():
    m = Mesh(["MAT_Slate", "MAT_TrimWhite"])
    m.hip(u0, u1, v0, v1, EW_SOFFIT, EW_EAVE, EW_P)
    m.finish(name)

# ---------------- link, garage, SE pavilion, gazebo ----------------
hb_link = base_h(10.1, 22.6, 0.1, 2.7)
m = Mesh(["MAT_BrickRed", "MAT_RoofMembrane"])
m.prism(LINK_POLY, hb_link, LINK_H, side=0, top=1)
lu0, lu1, lv0, lv1, lh = LINK_WALL
m.box(lu0, lu1, lv0, lv1, LINK_H - 0.2, lh)
m.finish("M_Link")

gu0, gu1, gv0, gv1 = GARAGE_WALL
hb_gar = base_h(gu0, gu1, gv0, gv1)
m = Mesh(["MAT_BrickRed"])
m.box(gu0, gu1, gv0, gv1, hb_gar, GARAGE_ROOF[4] + 0.02)
m.finish("M_Garage_Body")
ru0, ru1, rv0, rv1, rhb, rhe, rtop = GARAGE_ROOF
m = Mesh(["MAT_Slate", "MAT_TrimWhite"])
m.hip(ru0, ru1, rv0, rv1, rhb, rhe, top=rtop)
m.finish("M_Garage_Roof")

pu0, pu1, pv0, pv1 = PAV_WALL
hb_pav = base_h(pu0, pu1, pv0, pv1)
m = Mesh(["MAT_BrickRed"])
m.box(pu0, pu1, pv0, pv1, hb_pav, PAV_ROOF[4] + 0.02)
m.finish("M_Pavilion_Body")
ru0, ru1, rv0, rv1, rhb, rhe = PAV_ROOF
m = Mesh(["MAT_Slate", "MAT_TrimWhite"])
m.hip(ru0, ru1, rv0, rv1, rhb, rhe, p=(PAV_TOP - rhe) / ((rv1 - rv0) / 2))
m.finish("M_Pavilion_Roof")
qu0, qu1, qv0, qv1, qh = PAV_PORCH
m = Mesh(["MAT_BrickRed", "MAT_RoofMembrane"])
m.box(qu0, qu1, qv0, qv1 + 0.1, base_h(qu0, qu1, qv0, qv1), qh, side=0, top=1)
m.finish("M_Pavilion_Porch")

zu0, zu1, zv0, zv1, zhb, zhe, zht = GAZEBO
hb_gz = base_h(zu0, zu1, zv0, zv1)
# facade pass (Street View, Dec 2023 photosphere from Holyrood Rd, NE): an open carport with a dark hipped canopy on
# four slender dark posts over a parked car, not a walled gazebo
m = Mesh(["MAT_DarkBronze"])
for pu, pv in ((zu0 + 0.3, zv0 + 0.3), (zu1 - 0.3, zv0 + 0.3), (zu1 - 0.3, zv1 - 0.3), (zu0 + 0.3, zv1 - 0.3)):
    m.box(pu - 0.05, pu + 0.05, pv - 0.05, pv + 0.05, hb_gz, zhb + 0.02)
m.hip(zu0, zu1, zv0, zv1, zhb, zhe, p=(zht - zhe) / ((zu1 - zu0) / 2), edge=0, bot=0)
m.finish("M_Gazebo")

tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects)
for b in built:
    print("built", b)
print("bases main", hb_main, "wing", hb_ew, "link", hb_link, "garage", hb_gar, "pavilion", hb_pav, "gazebo", hb_gz,
      "TRIS", tris)

if __name__ != "__v__":
    g = {"REF_JSON": ROOT + f"/blender/reference/{SLUG}/ref.json", "MODEL_COLLECTION": TOP, "__name__": "__v__"}
    exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
    r = dict(g["result"])
    print("VERIFY", json.dumps(r))
    bpy.ops.wm.save_mainfile()
