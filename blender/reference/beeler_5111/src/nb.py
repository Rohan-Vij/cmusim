import json, math
import numpy as np
ROOT = "C:/Users/Rohan/Documents/code/2026/cmusim"
ref = json.load(open(ROOT + "/blender/reference/beeler_5111/ref.json"))
OX, OY, TH = 597.25, -79.822, 30.5
cs, sn = math.cos(math.radians(TH)), math.sin(math.radians(TH))
def g(p):
    dx, dy = p[0] - OX, p[1] - OY
    return (round(dx * cs + dy * sn, 1), round(-dx * sn + dy * cs, 1))
for n in ref["neighbors"]:
    o = n["outer"]
    gu = [g(p) for p in o]
    us = [a for a, b in gu]; vs = [b for a, b in gu]
    print(n["id"], repr(n["name"]), "u %.1f..%.1f v %.1f..%.1f" % (min(us), max(us), min(vs), max(vs)), "z", n["bottom"], n["top"])
