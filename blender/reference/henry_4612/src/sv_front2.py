# Export lane re-run of sv_front.py with the wall corners from the review (N wall v 14.95, gables u 1.18 / 9.65).
# N front (Henry St) from pano 6Hh7qyQp7shX-WnJcf_mdw (Nov 2024), heading 185, pitch 0, 60 deg vertical fov.
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4612/src/svcal.py").read())
NW, NE = G(1.18, 14.95), G(9.65, 14.95)
C, hd, f = fit(40.4464108, -79.9483174, 185, 553.4, [(NE, 635), (NW, 1068)])
x0, y0 = to_local(-79.9483174, 40.4464108)
print("pano local", round(x0, 2), round(y0, 2), "fitted", C.round(2), "hdg", round(math.degrees(hd), 2), "G", [round(t, 2) for t in toG(*C)])
zg = dem_at(*C)
print("DEM at cam", round(zg, 2), "at wall NE", round(dem_at(*G(9.5, 16.0)), 2), "NW", round(dem_at(*G(1.5, 16.0)), 2), "stair foot", round(dem_at(*G(8.5, 18.5)), 2))
for zc in (zg + 2.3, zg + 2.5):
    print("--- cam Z", round(zc, 2))
    rows = {
        "eave/soffit W (x1068,y40)": (1068, 40), "upper E casing top (676,24)": (676, 24), "upper E casing bot": (676, 152),
        "upper mid top (818,40)": (818, 40), "upper mid bot": (818, 160), "upper W top": (944, 52), "upper W bot": (944, 166),
        "gnd mid top (818,216)": (818, 216), "gnd mid bot": (818, 340), "gnd W top": (944, 221), "gnd W bot": (944, 340),
        "entabl top (640,206)": (640, 206), "door leaf top (684,270)": (684, 270), "door sill (684,398)": (684, 398),
        "door leaf R": (738, 398), "surround R": (778, 400), "transom top": (684, 232),
    }
    for k, (px, py) in rows.items():
        sx, Zz = on_wall(C, hd, f, zc, px, py, NE, NW)
        print(f"  {k:32s} u {9.65 - sx:6.2f}  h {Zz - 6.60:6.2f}")

# The corner fit makes the door 2.4 m tall and the eave h 7.9 (lidar 6.92-7.07), so heights use a local affine fix on the
# wall plane: h = HC + K * (h_fit - h_cam_fit), anchored on the door sill (h 0.85: landing + 4 risers of ~0.18 m to the
# sidewalk at h -0.09) and the frieze soffit at the W end (h 6.75, the lidar N eave 6.92 less the overhang depth).
zc = zg + 2.3
_, h_sill = on_wall(C, hd, f, zc, 684, 398, NE, NW)
_, h_sof = on_wall(C, hd, f, zc, 1068, 45, NE, NW)
h_sill -= 6.60; h_sof -= 6.60; hcam = zc - 6.60
K = (6.75 - 0.85) / (h_sof - h_sill)
HC = 0.85 - K * (h_sill - hcam)
print("affine K", round(K, 3), "HC", round(HC, 2))
U = lambda px: 9.65 - on_wall(C, hd, f, zc, px, 300, NE, NW)[0]
Hh = lambda px, py: HC + K * (on_wall(C, hd, f, zc, px, py, NE, NW)[1] - 6.60 - hcam)
for k, (xa, xb, ya, yb) in {"upper E": (676, 745, 24, 152), "upper mid": (818, 882, 40, 160), "upper W": (944, 1002, 52, 166),
                             "gnd mid": (818, 882, 216, 340), "gnd W": (944, 1002, 221, 340),
                             "door surround": (640, 778, 206, 400), "door leaf": (684, 738, 270, 398),
                             "sidelight E": (662, 670, 270, 398), "sidelight W": (746, 756, 270, 398),
                             "transom": (684, 738, 232, 262)}.items():
    print(f"{k:14s} u {U(xb):5.2f}..{U(xa):5.2f}  c {(U(xa) + U(xb)) / 2:5.2f}  h {Hh(xa, yb):5.2f}..{Hh(xa, ya):5.2f}")
