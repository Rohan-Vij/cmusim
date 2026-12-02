"""Terrain patches the FMS hero needs (review defects 1-3), in grid G, converted to the shared world frame.

    cd pipeline && uv run python ../blender/reference/fms_building/src/patches.py

Writes src/terrain_patches.json: a list in the data/terrain_patches.json format (mode min / max / set; z a number or
a world plane [a, b, c] = a + b x + c y). The export lane does not edit the shared data/terrain_patches.json; the
list goes into the manifest as `terrainPatchNeeded` for the integrate step, and renders/fixes/multi.py applies it
to REF_terrain in memory to preview it.

Every polygon reaches >= 1.2 m past the opening it serves into a solid at least that thick, so the one-cell
step between a patched and an unpatched DEM node always falls inside the model.
"""
import json
import math
from pathlib import Path

TH = math.radians(-15.5)
C, S = math.cos(TH), math.sin(TH)


def W(u, v):
    return [round(u * C - v * S, 2), round(u * S + v * C, 2)]


def rect(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def plane_u(u0, z0, k):
    """World plane for z = z0 + k (u - u0), u = x cos TH + y sin TH."""
    return [round(z0 - k * u0, 4), round(k * C, 5), round(k * S, 5)]


def inset(poly, d):
    """Inset a simple CCW-or-CW polygon by d (miter joins)."""
    n = len(poly)
    a = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    sg = 1 if a > 0 else -1
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -sg * (y1 - y0) / L, sg * (x1 - x0) / L        # inward normal
        lines.append(((x0 + nx * d, y0 + ny * d), (x1 - x0, y1 - y0)))
    out = []
    for i in range(n):
        (p, r), (q, s) = lines[i - 1], lines[i]
        den = r[0] * s[1] - r[1] * s[0]
        t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
        out.append((p[0] + t * r[0], p[1] + t * r[1]))
    return out


MAIN = [(-55.0, -168.8), (-46.3, -168.8), (-46.3, -173.9), (-46.4, -183.8), (-25.5, -180.2), (-22.0, -180.2),
        (-22.0, -194.75), (-55.0, -194.75)]
ROAD = plane_u(-22.5, -10.6, 1.15 / 25.7)       # yard road: -10.6 at the S yard (u -22.5) to -9.45 at the E portal (u 3.2)

PATCHES = [
    dict(id="fms_w_tunnel", mode="set", z=-14.15,
         g=[(-56.5, -188.4), (-55.0, -188.4), (-55.0, -189.5), (-48.0, -189.5), (-48.0, -179.3), (-55.0, -179.3),
            (-55.0, -180.4), (-56.5, -180.4)],
         note="FMS Building W road tunnel on Hamerschlag Dr (G u -55.0..-49.2, v -188.2..-180.6, crown -9.0): level "
              "road at the street grade (DEM -14.1..-14.26 in front). The 1 m DEM smears the wall into a slope up to the "
              "plaza (-4.5) and fills the arch. Polygon runs 1.2 m past the tunnel back and sides inside M_Main."),
    dict(id="fms_w_doors", mode="min", z=-13.95, g=rect(-59.0, -53.4, -196.2, -188.8),
         note="FMS Building grey roll-up door on the W face (v -193.1..-190.1) and the brown roll-up door on the tower N "
              "face (u -58.3..-55.3): street grade in front of both instead of the 2 m DEM bank. Inner parts lie in "
              "M_Main / M_Tower."),
    dict(id="fms_yard_road", mode="set", z=ROAD, g=rect(-22.8, 3.0, -218.7, -210.5),
         note="FMS Building yard road passage (G v -217.4..-211.8, head -5.2) from the S service yard under the lane "
              "deck, the roof walk and the east wing to the E drive-through ('Overhead Clearance 13'9\"'): a plane from "
              "-10.6 at the yard to -9.45 at the E portal. Lateral margins 1.3 m into the solids (bottoms <= -11.5)."),
    dict(id="fms_e_drive", mode="min", z=-9.45, g=rect(3.0, 5.0, -217.6, -211.6),
         note="FMS Building E drive-through apron under the canopy: road at -9.45 (DEM rises to -9.1)."),
    dict(id="fms_lane_deck", mode="min", z=-4.75, g=inset(rect(-21.6, -18.35, -227.5, -208.6), 0.3),
         note="FMS Building lane deck (M_LaneDeck top -4.42): keeps the DEM (-4.47..-4.6 at its N end) 0.3 m under the "
              "deck surface so they cannot z-fight."),
    dict(id="fms_plaza", mode="min", z=-4.65, g=inset(MAIN, 0.5),
         note="FMS Building roof plaza (M_Main paving -4.40; NW corner rises to -3.34 toward the CIC): the lidar "
              "classifies the plaza as ground, so the DEM sits 0-16 cm under the paving and up to 0.86 m over it in "
              "the NW corner. Lowered 0.25 m under the paving, polygon = the M_Main outline inset 0.5 m."),
]

out = []
for p in PATCHES:
    q = {k: p[k] for k in ("id", "note", "mode", "z")}
    q["polygon"] = [W(u, v) for u, v in p["g"]]
    q["_polygonG"] = [[round(u, 2), round(v, 2)] for u, v in p["g"]]
    out.append(q)
Path(__file__).with_name("terrain_patches.json").write_text(json.dumps(out, indent=1))
print(json.dumps([[p["id"], p["mode"], p["z"], len(p["polygon"])] for p in out]))
