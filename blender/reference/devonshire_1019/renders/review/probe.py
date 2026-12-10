"""Read-only probe for the review (never saves): door sills vs grade, the rear canopy vs the back door, chimney caps.
    blender -b blender/devonshire_1019.blend --python blender/reference/devonshire_1019/renders/review/probe.py
"""
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
MS = {"__name__": "__v__"}
exec(open(ROOT + "/blender/reference/devonshire_1019/src/massing.py").read(), MS)
G, dem_at = MS["G"], MS["dem_at"]
gzu = lambda u, v: dem_at(*G(u, v))
UE = MS["MAIN_WALL"][1]; WV0 = MS["WING_WALL"][2]; EL_U1 = MS["ELL_WALL"][1]
doors = {
    "front (stoop 9.62)": (159.6, 181.10, -1, 0, 9.65),
    "back door E_MainN": (UE, 186.95, 1, 0, gzu(UE + 0.6, 187.0) + 0.18),
    "wing S patio door": (170.85, WV0, 0, -1, gzu(170.85, WV0 - 0.8) + 0.18),
    "ell E door": (EL_U1, 181.40, 1, 0, gzu(EL_U1 + 0.8, 181.4) + 0.18),
}
for n, (u, v, du, dv, zd) in doors.items():
    g = [round(gzu(u + du * d, v + dv * d), 2) for d in (0.1, 0.3, 0.6, 1.0, 1.5)]
    print("DOOR", n, "sill", round(zd, 2), "DEM at 0.1/0.3/0.6/1.0/1.5 m out", g, "sill-DEM(0.3)", round(zd - g[1], 2))
print("CANOPY", MS["REAR_PORCH"], "back door head", round(doors["back door E_MainN"][4] + 2.05, 2))
print("STACKS", MS["STACKS"])
