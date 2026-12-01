"""Pass 4 overrides (fixes after review): merge p4_spec.json (written by extract_p4.py) into massing_spec.json.
Imported by massing.py and facades.py so both see the same tiers:
  * M_Gates_Main's hole becomes the lightwell hole at the collar (lip rect + lip run), not the OSM courtyard quad
  * the raster M_Gates_Roof_* blobs are replaced by a few facade-grid boxes per lidar layer (M_Gates_Roof_L0/L1/L2)
  * new tiers: M_Gates_Podium (SW concrete garage base, lidar deck 4.0), M_Gates_SWRamp (glazed ramp enclosure on the
    SW face, sloped roof), M_Gates_NorthLow (one-storey planted roof against the Gates north wall)
"""
import json
import math

SRC = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/gates_hillman/src"


def load_spec():
    spec = json.load(open(SRC + "/massing_spec.json"))
    p4 = json.load(open(SRC + "/p4_spec.json"))
    tiers = {t["name"]: t for t in spec["tiers"]}
    tiers["M_Gates_Main"]["rings"] = [tiers["M_Gates_Main"]["rings"][0], p4["lightwell"]["hole"]]
    tiers["M_Gates_Main"]["src"] += "; lightwell hole from lidar (pass 4)"
    spec["roof"] = [r for r in spec["roof"] if not r.get("group", r["name"]).startswith("M_Gates_Roof")]
    zr = tiers["M_Gates_Main"]["top"]
    for lay in p4["gates_roof"]:
        for k, r in enumerate(lay["rects"]):
            spec["roof"].append({"name": f"M_Gates_Roof_L{lay['layer']}_{k + 1:02d}", "group": f"M_Gates_Roof_L{lay['layer']}",
                                 "rings": [r["ring"]], "top": r["top"], "base": round(zr - 0.05, 2), "plane": None})
    pod = p4["podium"]
    spec["tiers"].append({"name": "M_Gates_Podium", "rings": [pod["ring"]], "top": pod["top"], "bottom": pod["bottom"],
                          "mat": "MAT_Concrete", "src": "lidar deck 3.8-4.1 SW of Gates: roof of the concrete garage base (pass 4)"})
    ra = p4["ramp"]
    (ax, ay), (bx, by) = ra["a"], ra["b"]
    L = math.hypot(bx - ax, by - ay)
    dx, dy = (bx - ax) / L, (by - ay) / L
    k = (ra["z"][1] - ra["z"][0]) / L
    plane = [ra["z"][0] - k * (ax * dx + ay * dy), k * dx, k * dy]
    spec["tiers"].append({"name": "M_Gates_SWRamp", "rings": [ra["ring"]], "top": min(ra["z"]), "top_max": max(ra["z"]),
                          "plane": plane, "bottom": ra["bottom"] - 0.05, "mat": "MAT_GlassCurtain",
                          "src": "lidar ledge 11.7 -> 18.4 along the SW face: glazed ramp enclosure (pass 4)"})
    nl = p4["north_low"]
    spec["tiers"].append({"name": "M_Gates_NorthLow", "rings": [nl["ring"]], "top": nl["top"], "bottom": nl["bottom"],
                          "mat": "MAT_ZincDark", "src": "lidar 11.3-11.9 against the Gates north wall: planted low roof (pass 4)"})
    spec["p4"] = p4
    return spec
